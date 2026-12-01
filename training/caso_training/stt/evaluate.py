"""WER evaluation of speech recognition models on the recorded test set (Phase 2).

Each model is a command that takes a WAV path and prints the transcript on stdout.
Any engine can be compared without changing code, for example whisper.cpp or
sherpa-onnx, once its licence is recorded in docs/third_party.md::

    uv run python -m caso_training.stt.evaluate \\
        --root ../tools/recorder/data \\
        --model "whisper-base-generic=whisper-cli -m /models/ggml-base.bin -l pt -nt -f {wav}" \\
        --model "candidate=/path/to/other-engine {wav}" \\
        --baseline whisper-base-generic \\
        --out ../training/stt_eval/results

The baseline is the generic model of the same size as the candidate (CLAUDE.md
section 2.4). The report gives the paired difference of each model against it.
Host timings are labelled HOST and are not device measurements (CLAUDE.md rule 1).
"""

from __future__ import annotations

import argparse
import csv
import json
import shlex
import statistics
import subprocess
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from caso_training.stt.recorder import load_volunteer, read_manifest
from caso_training.stt.wer import Interval, Pair, count, paired_difference, wer_with_interval


class EvalError(Exception):
    """The evaluation cannot run as asked (bad model spec, no recordings, engine failed)."""


@dataclass(frozen=True)
class ModelSpec:
    name: str
    command: str


def parse_model_spec(text: str) -> ModelSpec:
    """Parse ``name=command`` where the command contains the ``{wav}`` placeholder."""
    name, sep, command = text.partition("=")
    if not sep or not name.strip() or "{wav}" not in command:
        raise EvalError(f"model spec must be 'name=command with {{wav}}': {text!r}")
    return ModelSpec(name.strip(), command.strip())


@dataclass(frozen=True)
class Result:
    utt_id: str
    reference: str
    hypothesis: str
    seconds: float
    duration_s: float


def transcribe(spec: ModelSpec, wav: Path, timeout_s: float) -> tuple[str, float]:
    args = shlex.split(spec.command.replace("{wav}", shlex.quote(str(wav))))
    start = time.perf_counter()
    try:
        proc = subprocess.run(args, capture_output=True, text=True, timeout=timeout_s, check=False)
    except FileNotFoundError as error:
        raise EvalError(f"{spec.name}: command not found: {args[0]}") from error
    elapsed = time.perf_counter() - start
    if proc.returncode != 0:
        raise EvalError(f"{spec.name}: exit {proc.returncode}: {proc.stderr.strip()[:300]}")
    return proc.stdout.strip(), elapsed


def included_rows(root: Path) -> list[dict[str, str]]:
    """Utterances whose volunteer has not withdrawn consent."""
    rows = read_manifest(root / "manifest.csv")
    kept: list[dict[str, str]] = []
    for row in rows:
        volunteer = load_volunteer(root, row["volunteer"])
        if not volunteer.get("withdrawn_at"):
            kept.append(row)
    return kept


def dataset_mark(root: Path) -> str:
    """``""`` for a real dataset, ``SAMPLE_`` otherwise (CLAUDE.md rule 1)."""
    info = root / "dataset.json"
    if info.exists() and json.loads(info.read_text(encoding="utf-8")).get("status") == "real":
        return ""
    return "SAMPLE_"


def run_model(
    spec: ModelSpec, root: Path, rows: list[dict[str, str]], timeout_s: float
) -> list[Result]:
    results: list[Result] = []
    for row in rows:
        hypothesis, seconds = transcribe(spec, root / row["wav"], timeout_s)
        results.append(
            Result(row["utt_id"], row["reference"], hypothesis, seconds, float(row["duration_s"]))
        )
    return results


def _pairs(results: list[Result]) -> list[Pair]:
    return [Pair(r.reference, r.hypothesis) for r in results]


def evaluate(
    root: Path,
    models: list[ModelSpec],
    baseline: str,
    out_dir: Path,
    timeout_s: float = 120.0,
    today: date | None = None,
) -> Path:
    if not models:
        raise EvalError("give at least one --model")
    names = [m.name for m in models]
    if baseline not in names:
        raise EvalError(f"baseline {baseline!r} is not one of the models")
    rows = included_rows(root)
    if not rows:
        raise EvalError(f"no recordings in {root / 'manifest.csv'}")

    all_results = {m.name: run_model(m, root, rows, timeout_s) for m in models}
    mark = dataset_mark(root)
    stamp = (today or date.today()).isoformat()
    out_dir.mkdir(parents=True, exist_ok=True)

    csv_path = out_dir / f"{mark}WER_utterances_{stamp}.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            ["model", "utt_id", "reference", "hypothesis", "ref_words", "edits", "wer", "seconds"]
        )
        for name, results in all_results.items():
            for result in results:
                one = count(Pair(result.reference, result.hypothesis))
                writer.writerow(
                    [
                        name,
                        result.utt_id,
                        result.reference,
                        result.hypothesis,
                        one.ref_words,
                        one.edits,
                        f"{one.wer:.4f}",
                        f"{result.seconds:.3f}",
                    ]
                )

    base_pairs = _pairs(all_results[baseline])
    lines = [
        f"# {mark}WER report, {stamp}",
        "",
        f"Dataset: {len(rows)} utterances, {len({r['volunteer'] for r in rows})} volunteers. "
        + ("Real recordings." if not mark else "SAMPLE: not real recordings, not a result."),
        f"Baseline (generic model of the same size): `{baseline}`.",
        "Normalisation and intervals: see `caso_training/stt/wer.py`. Intervals are 95% bootstrap.",
        "Times are HOST timings (this computer), not device measurements.",
        "",
        "| Model | WER | 95% interval | Edits / reference words | Median s per clip (HOST) | Real-time factor (HOST) | Difference to baseline (95% interval) |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    summary: dict[str, object] = {}
    for model in models:
        results = all_results[model.name]
        pairs = _pairs(results)
        interval: Interval = wer_with_interval(pairs)
        counts = [count(p) for p in pairs]
        edits = sum(c.edits for c in counts)
        words = sum(c.ref_words for c in counts)
        median_s = statistics.median(r.seconds for r in results)
        rtf = sum(r.seconds for r in results) / sum(r.duration_s for r in results)
        if model.name == baseline:
            diff_text = "baseline"
            diff_value: object = None
        else:
            diff = paired_difference(pairs, base_pairs)
            diff_text = (
                f"{diff.point * 100:+.2f} pp ({diff.low * 100:+.2f} to {diff.high * 100:+.2f})"
            )
            diff_value = {"point": diff.point, "low": diff.low, "high": diff.high}
        lines.append(
            f"| `{model.name}` | {interval.point * 100:.2f}% | {interval.low * 100:.2f}% to {interval.high * 100:.2f}% "
            f"| {edits} / {words} | {median_s:.3f} | {rtf:.3f} | {diff_text} |"
        )
        summary[model.name] = {
            "wer": interval.point,
            "low": interval.low,
            "high": interval.high,
            "edits": edits,
            "ref_words": words,
            "diff_to_baseline": diff_value,
        }

    md_path = out_dir / f"{mark}WER_{stamp}.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out_dir / f"{mark}WER_{stamp}.json").write_text(
        json.dumps({"mark": mark or "REAL", "baseline": baseline, "models": summary}, indent=2)
        + "\n",
        encoding="utf-8",
    )
    return md_path


def _main() -> None:
    parser = argparse.ArgumentParser(description="WER of speech recognition models on the test set")
    parser.add_argument("--root", type=Path, required=True, help="dataset root with manifest.csv")
    parser.add_argument("--model", action="append", required=True, help="name=command with {wav}")
    parser.add_argument("--baseline", required=True, help="name of the generic same-size model")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--timeout", type=float, default=120.0)
    args = parser.parse_args()
    specs = [parse_model_spec(text) for text in args.model]
    report = evaluate(args.root, specs, args.baseline, args.out, args.timeout)
    print(f"report: {report}")


if __name__ == "__main__":
    try:
        _main()
    except EvalError as error:
        raise SystemExit(f"error: {error}") from error
