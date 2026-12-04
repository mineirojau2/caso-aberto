"""Teacher answers to the case questions, on the PC GPU (distillation, step 2).

The teacher is Qwen2.5-7B-Instruct, GGUF Q6_K (approved 2026-12-02; docs/third_party.md). It runs
through llama-cpp-python with every layer on the GPU (``n_gpu_layers=-1``). The model folder is
given on the command line. Nothing here downloads a model or calls a network service.

For each generated case, every suspect is asked where they were at the time of the crime (the
fixed questions of the text loop). ``caso_training.dialogue.loop.play_case`` writes each answer,
with its retries and the checks of ``check_reply``. Lines that needed the template fallback are
left out. The rest go through ``caso_training.distill_screen``, which adds the duplicate check.

Usage (Windows PowerShell, from training/, after the GPU runtime is installed):
    uv run python -m caso_training.free_gen.generate --model-dir "<PASTA_DO_MODELO>" --start-seed 0 --cases 200 --out-dir ..\\free_gen_runs\\lote_01
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

from caso_training.dialogue.boca import Generator
from caso_training.dialogue.loop import play_case
from caso_training.dialogue.policy_rules import choose_act, suspect_questions
from caso_training.distill_screen.screen import run_screen
from caso_training.world.generator import generate
from caso_training.world.verifier import verify

GENERATOR_VERSION = "0.1.0"
TEACHER_NAME = "Qwen2.5-7B-Instruct-GGUF Q6_K @bb5d59e"
TEACHER_FILE_GLOB = "qwen2.5-7b-instruct-q6_k-00001-of-*.gguf"
DEFAULT_START_SEED = 0
DEFAULT_CASES = 200
DEFAULT_N_GPU_LAYERS = -1
PROGRESS_EVERY = 10


class LlamaTeacher:
    """The approved GGUF teacher on the GPU through llama-cpp-python. Imported lazily.

    Sampling matches the approved batches: temperature 0.8, top_p 0.9. The seed is fixed when the
    model loads, so a run with the same seed and inputs is reproducible on the same PC.
    """

    def __init__(
        self,
        model_dir: Path,
        n_gpu_layers: int = DEFAULT_N_GPU_LAYERS,
        n_ctx: int = 4096,
        seed: int = 20261204,
    ) -> None:
        if not model_dir.is_dir():
            raise FileNotFoundError(f"pasta do modelo não encontrada: {model_dir}")
        shards = sorted(model_dir.rglob(TEACHER_FILE_GLOB))
        if not shards:
            raise FileNotFoundError(f"arquivo {TEACHER_FILE_GLOB} não encontrado em: {model_dir}")
        from llama_cpp import Llama

        self.file_name = shards[0].name
        self._llm = Llama(
            model_path=str(shards[0]),
            n_gpu_layers=n_gpu_layers,
            n_ctx=n_ctx,
            seed=seed,
            verbose=False,
        )
        self.name = f"{TEACHER_NAME} (llama-cpp-python, n_gpu_layers={n_gpu_layers})"

    def generate(self, messages: list[dict[str, str]], max_new_tokens: int) -> str:
        out = self._llm.create_chat_completion(
            messages=messages, max_tokens=max_new_tokens, temperature=0.8, top_p=0.9
        )
        return str(out["choices"][0]["message"]["content"]).strip()


def cases_from_seeds(start_seed: int, count: int) -> tuple[list[tuple[int, dict[str, Any]]], int]:
    """Verified cases for the seeds ``start_seed .. start_seed + count - 1``, and how many failed."""
    cases: list[tuple[int, dict[str, Any]]] = []
    rejected = 0
    for seed in range(start_seed, start_seed + count):
        spec = generate(seed)
        if verify(spec).ok:
            cases.append((seed, spec))
        else:
            rejected += 1
    return cases, rejected


def records_for_case(
    spec: dict[str, Any], case_id: str, teacher: Generator, teacher_name: str
) -> tuple[list[dict[str, Any]], Counter[str]]:
    """One input record (screen schema 0.1) per suspect, for the lines that passed the checks."""
    questions = suspect_questions(spec)
    run = play_case(spec, questions, teacher)
    rows: list[dict[str, Any]] = []
    stats: Counter[str] = Counter()
    for question, turn, diag in zip(questions, run.turns, run.diagnostics, strict=True):
        stats["lines"] += 1
        if diag.fallback_used or diag.final_issues:
            stats["left_out_failed_checks"] += 1
            continue
        decision = choose_act(spec, question)
        claim = decision.claim
        if claim is not None and (claim.room is None or claim.t is None):
            stats["left_out_incomplete_claim"] += 1
            continue
        rows.append(
            {
                "schema_version": "0.1",
                "case_id": case_id,
                "speaker": question.who,
                "question": question.text(),
                "answer": turn["reply_text"],
                "max_words": int(decision.act["max_words"]),
                "rooms": list(spec["setting"]["rooms"]),
                "claim": None if claim is None else {"room": claim.room, "t": claim.t},
                "teacher": teacher_name,
                "attempts": diag.attempts,
            }
        )
    return rows, stats


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    text = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows)
    path.write_text(text, encoding="utf-8")


def run_generation(
    cases: list[tuple[int, dict[str, Any]]],
    teacher: Generator,
    out_dir: Path,
    cases_rejected: int = 0,
    progress: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """Write the teacher's lines for ``cases``, screen them, and write the run manifest."""
    out_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    stats: Counter[str] = Counter()
    for index, (seed, spec) in enumerate(cases, start=1):
        case_rows, case_stats = records_for_case(spec, f"case{seed:05d}", teacher, teacher.name)
        rows.extend(case_rows)
        stats.update(case_stats)
        if progress is not None and index % PROGRESS_EVERY == 0:
            progress(f"{index} de {len(cases)} casos, {len(rows)} linhas")

    raw_path = out_dir / "SYNTHETIC_free_gen_raw.jsonl"
    _write_jsonl(raw_path, rows)
    screen = run_screen(raw_path, out_dir / "screen", marker="SYNTHETIC")
    manifest: dict[str, Any] = {
        "generator_version": GENERATOR_VERSION,
        "marker": "SYNTHETIC",
        "teacher": teacher.name,
        "teacher_file": getattr(teacher, "file_name", None),
        "cases_verified": len(cases),
        "cases_rejected_by_verifier": cases_rejected,
        "case_ids": [f"case{seed:05d}" for seed, _ in cases],
        "lines": stats["lines"],
        "left_out": {
            "failed_checks": stats["left_out_failed_checks"],
            "incomplete_claim": stats["left_out_incomplete_claim"],
        },
        "raw_records": len(rows),
        "screen": {
            "accepted": screen["accepted"],
            "rejected": screen["rejected"],
            "rejections_by_issue": screen["rejections_by_issue"],
            "outputs_dir": "screen",
        },
    }
    (out_dir / "SYNTHETIC_free_gen.manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def _require_empty(out_dir: Path) -> None:
    if out_dir.exists() and (not out_dir.is_dir() or any(out_dir.iterdir())):
        raise FileExistsError(f"a pasta de saída já tem arquivos: {out_dir}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Teacher answers on the PC GPU (SYNTHETIC).")
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--start-seed", type=int, default=DEFAULT_START_SEED)
    parser.add_argument("--cases", type=int, default=DEFAULT_CASES)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--n-gpu-layers", type=int, default=DEFAULT_N_GPU_LAYERS)
    args = parser.parse_args(argv)
    try:
        if args.cases <= 0 or args.start_seed < 0:
            raise ValueError("--cases must be positive and --start-seed must not be negative")
        _require_empty(args.out_dir)
        cases, rejected = cases_from_seeds(args.start_seed, args.cases)
        teacher = LlamaTeacher(args.model_dir, n_gpu_layers=args.n_gpu_layers)
        manifest = run_generation(
            cases, teacher, args.out_dir, cases_rejected=rejected, progress=print
        )
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(
        f"{manifest['cases_verified']} cases, {manifest['raw_records']} lines, "
        f"{manifest['screen']['accepted']} accepted -> {args.out_dir}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
