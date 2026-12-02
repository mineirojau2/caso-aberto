"""Measure the teacher's throughput on this machine before estimating volume and time (Phase 5).

Usage (on the machine that will generate the data, from training/):
    python -m caso_training.data_gen.bench_teacher --lines 20 --out reports

Writes a JSON with the hardware it ran on. The marker is DEVICE_BENCH: a measurement on one
machine, with a few prompts. It is not a dataset and not a model result.
"""

from __future__ import annotations

import argparse
import json
import platform
import random
import statistics
import time
from pathlib import Path
from typing import Any

from caso_training.data_gen.teacher import (
    GGUF_REPO,
    GGUF_REVISION,
    TEACHER_MODEL,
    TEACHER_REVISION,
    GgufTeacher,
    QwenTeacher,
    fetch_gguf,
)
from caso_training.world.generator import generate
from caso_training.world.verifier import verify

REPORTS = Path(__file__).resolve().parents[2] / "reports"


def hardware() -> dict[str, Any]:
    info: dict[str, Any] = {"platform": platform.platform(), "python": platform.python_version()}
    try:
        import torch

        info["torch"] = str(torch.__version__)
        info["cuda_available"] = bool(torch.cuda.is_available())
        if torch.cuda.is_available():
            info["gpu"] = torch.cuda.get_device_name(0)
            info["gpu_memory_gb"] = round(
                torch.cuda.get_device_properties(0).total_memory / 2**30, 1
            )
    except ImportError:
        info["torch"] = "not installed"
    return info


def make(backend: str, device: str | None, model_dir: Path, threads: int) -> Any:
    if backend == "gguf":
        fetch_gguf(model_dir)
        return GgufTeacher(model_dir, n_gpu_layers=-1, n_threads=threads)
    return QwenTeacher(device)


def bench(
    lines: int,
    rng_seed: int,
    backend: str = "transformers",
    device: str | None = None,
    model_dir: Path = Path("models"),
    threads: int = 4,
) -> dict[str, Any]:
    if backend == "transformers":
        import torch

        torch.set_num_threads(threads)
    teacher = make(backend, device, model_dir, threads)
    rng = random.Random(rng_seed)
    messages: list[list[dict[str, str]]] = []
    seed = 0
    while len(messages) < lines:
        spec = generate(seed)
        seed += 1
        if verify(spec).ok:
            from caso_training.data_gen.sheets import varied_sheet
            from caso_training.dialogue.boca import build_messages
            from caso_training.dialogue.policy_rules import MAX_WORDS, choose_act, suspect_questions

            for question in suspect_questions(spec):
                if len(messages) >= lines:
                    break
                decision = choose_act(spec, question)
                character = next(c for c in spec["characters"] if c["id"] == question.who)
                messages.append(
                    build_messages(varied_sheet(character, rng), decision.act, question, MAX_WORDS)
                )
    times: list[float] = []
    tokens: list[int] = []
    for prompt in messages:
        start = time.perf_counter()
        reply = teacher.generate(prompt, 80)
        times.append(time.perf_counter() - start)
        tokens.append(teacher.count_tokens(reply))
    total = sum(times)
    return {
        "marker": "DEVICE_BENCH",
        "backend": backend,
        "model": f"{TEACHER_MODEL}@{TEACHER_REVISION}"
        if backend == "transformers"
        else f"{GGUF_REPO}@{GGUF_REVISION}",
        "threads": threads,
        "teacher": teacher.name,
        "lines": len(times),
        "hardware": hardware(),
        "seconds_per_line_median": statistics.median(times),
        "seconds_per_line_mean": statistics.fmean(times),
        "output_tokens_per_second": (sum(tokens) / total) if total > 0 else 0.0,
        "lines_per_hour": (len(times) / total * 3600) if total > 0 else 0.0,
        "note": "few prompts, one machine; first call includes warm-up. Not a dataset result.",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lines", type=int, default=20)
    parser.add_argument("--rng-seed", type=int, default=5)
    parser.add_argument("--device", default=None, help="cpu or cuda; default: cuda if available")
    parser.add_argument("--backend", default="transformers", choices=["transformers", "gguf"])
    parser.add_argument("--model-dir", type=Path, default=Path("models/qwen2.5-7b-instruct-gguf"))
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--out", type=Path, default=REPORTS)
    args = parser.parse_args(argv)
    result = bench(
        args.lines, args.rng_seed, args.backend, args.device, args.model_dir, args.threads
    )
    args.out.mkdir(parents=True, exist_ok=True)
    name = platform.node().replace(" ", "_") or "machine"
    path = args.out / f"DEVICE_BENCH_phase5_teacher_{name}.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
