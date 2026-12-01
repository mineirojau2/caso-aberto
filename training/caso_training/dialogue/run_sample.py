"""Run the Phase 4 text loop on generated cases and write SAMPLE reports.

Usage (from training/):
    python -m caso_training.dialogue.run_sample --backend qwen --cases 10
    python -m caso_training.dialogue.run_sample --backend control --cases 10

Every output file carries the SAMPLE marker. Nothing here is a device measurement.
"""

from __future__ import annotations

import argparse
import csv
import json
import platform
import subprocess
from pathlib import Path
from typing import Any

from caso_training.dialogue.boca import MODEL_ID, MODEL_REVISION, Generator
from caso_training.dialogue.loop import CaseRun, play_case
from caso_training.dialogue.metrics import aggregate, build_rows
from caso_training.dialogue.policy_rules import suspect_questions
from caso_training.world.generator import generate
from caso_training.world.verifier import verify

REPORTS = Path(__file__).resolve().parents[2] / "reports"


def _make_generator(backend: str) -> tuple[Generator | None, str]:
    if backend == "control":
        return None, "control: template only, no model"
    from caso_training.dialogue.boca import QwenGenerator

    gen = QwenGenerator(MODEL_ID, MODEL_REVISION)
    return gen, gen.name


def _git_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            cwd=Path(__file__).resolve().parent,
        )
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _versions() -> dict[str, str]:
    info = {"python": platform.python_version(), "platform": platform.platform()}
    for name in ("torch", "transformers"):
        try:
            module = __import__(name)
            info[name] = str(module.__version__)
        except ImportError:
            info[name] = "not installed"
    return info


def run(backend: str, cases: int) -> dict[str, Any]:
    generator, label = _make_generator(backend)
    specs: dict[str, dict[str, Any]] = {}
    runs: list[CaseRun] = []
    skipped: list[int] = []
    for seed in range(cases):
        spec = generate(seed)
        if not verify(spec).ok:
            skipped.append(seed)
            continue
        case_id = f"case{seed:05d}"
        specs[case_id] = spec
        runs.append(play_case(spec, suspect_questions(spec), generator))
    rows = build_rows(specs, runs)
    return {
        "marker": "SAMPLE",
        "backend": label,
        "cases_requested": cases,
        "cases_skipped_by_verifier": skipped,
        "commit": _git_commit(),
        "environment": _versions(),
        "summary": aggregate(rows),
        "turns": [t for r in runs for t in r.turns],
        "diagnostics": [
            {
                "case_id": r.case_id,
                "turn_index": d.turn_index,
                "who": d.who,
                "act": d.act,
                "attempts": d.attempts,
                "first_issues": d.first_issues,
                "final_issues": d.final_issues,
                "fallback_used": d.fallback_used,
                "raw_outputs": d.raw_outputs,
            }
            for r in runs
            for d in r.diagnostics
        ],
    }


def write_reports(result: dict[str, Any], backend: str, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    stem = f"SAMPLE_phase4_{backend}"
    (out / f"{stem}_metrics.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    with (out / f"{stem}_turns.jsonl").open("w", encoding="utf-8") as fh:
        for turn, diag in zip(result["turns"], result["diagnostics"], strict=True):
            fh.write(json.dumps({"turn": turn, "diagnostics": diag}, ensure_ascii=False) + "\n")
    s = result["summary"]
    lines = [
        f"# SAMPLE: Phase 4 text loop, backend `{backend}`",
        "",
        "Marker: SAMPLE (few cases, lexical metrics, host CPU timings, not a device measurement).",
        f"Backend: {result['backend']}. Commit: {result['commit']}. Cases: {s['cases']} "
        f"(requested {result['cases_requested']}, skipped by verifier: "
        f"{result['cases_skipped_by_verifier']}). Turns: {s['turns']}.",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Act fidelity (lexical) | {s['act_fidelity']:.2f} |",
        f"| Persona ok (no meta term) | {s['persona_ok']:.2f} |",
        f"| Contradiction, first raw line | {s['contradiction_first_attempt']:.2f} |",
        f"| Contradiction, final line | {s['contradiction_final']:.2f} |",
        f"| Length within max_words | {s['length_ok']:.2f} |",
        f"| Words per line (mean) | {s['words_mean']:.1f} |",
        f"| Fallback to template | {s['fallback_rate']:.2f} |",
        f"| Attempts per turn (mean) | {s['attempts_mean']:.2f} |",
        f"| Boca time, median / p90 (ms, host CPU) | {s['boca_ms_median']:.0f} / {s['boca_ms_p90']:.0f} |",
        f"| Turn time, median / p90 (ms, host CPU) | {s['turn_ms_median']:.0f} / {s['turn_ms_p90']:.0f} |",
        "",
        "Act fidelity by act: "
        + ", ".join(f"{k} {v:.2f}" for k, v in s["act_fidelity_by_act"].items()),
        "",
        "LLM judge: not run. Hand review: pending (see SAMPLE_phase4_hand_review_pending.csv).",
        "",
        f"Environment: {json.dumps(result['environment'], ensure_ascii=False)}",
    ]
    (out / f"{stem}_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_hand_review(result: dict[str, Any], out: Path, every: int = 3) -> None:
    """Sample of lines for the founder's hand review; scores stay empty until he fills them."""
    path = out / "SAMPLE_phase4_hand_review_pending.csv"
    fields = ["turn_id", "act", "player_text", "reply_text", "fidelity_1_5", "persona_1_5", "notes"]
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for turn in result["turns"][::every]:
            writer.writerow(
                {
                    "turn_id": turn["turn_id"],
                    "act": turn["dialog_act"]["act"],
                    "player_text": turn["player_text"],
                    "reply_text": turn["reply_text"],
                    "fidelity_1_5": "",
                    "persona_1_5": "",
                    "notes": "",
                }
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=["qwen", "control"], required=True)
    parser.add_argument("--cases", type=int, default=10)
    parser.add_argument("--out", type=Path, default=REPORTS)
    args = parser.parse_args()
    result = run(args.backend, args.cases)
    write_reports(result, args.backend, args.out)
    if args.backend == "qwen":
        write_hand_review(result, args.out)
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
