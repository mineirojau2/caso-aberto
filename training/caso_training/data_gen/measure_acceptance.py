"""Measure the teacher's acceptance rate on a few seeds, and print sample lines side by side.

Used before and after a prompt or retry change (Phase 5). It runs the same pair code as the
progress app, but only for the seeds given, so a run of 10 to 20 pairs takes minutes, not hours.

Usage (from training/, on the machine with the model):
    python -m caso_training.data_gen.measure_acceptance --backend gguf --model-dir <dir> --seeds 0-2
    python -m caso_training.data_gen.measure_acceptance --backend fixture --seeds 0-2

The output is marked SAMPLE (fixture) or CPU_RUN/GPU_RUN (real teacher). It is not a dataset.
"""

from __future__ import annotations

import argparse
import random
from collections import Counter
from pathlib import Path
from typing import Any

from caso_training.data_gen.pairs import build_pairs
from caso_training.data_gen.pipeline import EchoFixture, parse_seeds
from caso_training.world.generator import generate
from caso_training.world.verifier import verify


def make(backend: str, model_dir: Path | None, n_threads: int) -> Any:
    if backend == "fixture":
        return EchoFixture()
    from caso_training.data_gen.teacher import GgufTeacher

    if model_dir is None:
        raise SystemExit("--model-dir is required for the gguf backend")
    return GgufTeacher(model_dir, n_gpu_layers=-1, n_threads=n_threads)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--backend", default="gguf", choices=["gguf", "fixture"])
    parser.add_argument("--model-dir", type=Path, default=None)
    parser.add_argument("--seeds", default="0-2")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--rng-seed", type=int, default=5)
    args = parser.parse_args(argv)

    teacher = make(args.backend, args.model_dir, args.threads)
    rng = random.Random(args.rng_seed)
    marker = "SAMPLE" if args.backend == "fixture" else "GPU_RUN"
    pairs: list[Any] = []
    for seed in parse_seeds(args.seeds):
        spec = generate(seed)
        if not verify(spec).ok:
            continue
        pairs.extend(build_pairs(spec, seed, teacher, rng))

    accepted = sum(p.accepted for p in pairs)
    reasons: Counter[str] = Counter()
    for pair in pairs:
        for attempt in pair.attempt_log:
            if not attempt["accepted"]:
                reasons.update(issue.split(":", 1)[0] for issue in attempt["issues"])
    print(f"[{marker}] teacher: {teacher.name}")
    print(f"pairs: {len(pairs)}  accepted: {accepted}  rate: {accepted / len(pairs):.2%}" if pairs else "no pairs")
    print(f"attempts: {sum(p.attempts for p in pairs)}  rejection reasons: {dict(sorted(reasons.items()))}")
    print("--- sample (teacher line, accepted or last attempt) ---")
    for pair in pairs[:3]:
        line = pair.target if pair.accepted else (pair.attempt_log[-1]["line"] if pair.attempt_log else "")
        status = "OK " if pair.accepted else "NAO"
        print(f"[{status}] {pair.pair_id} {pair.speaker} ({pair.act['act']}): {line}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
