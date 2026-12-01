"""Generate a pair dataset from Phase 3 cases with a chosen teacher (CLAUDE.md 8, Fase 5).

Usage (from training/):
    python -m caso_training.data_gen.pipeline --seeds 0-4 --teacher fixture --out reports

``fixture`` echoes the act's content and exists to test the pipeline. ``qwen2.5-7b-instruct`` is the
approved teacher (see docs/third_party.md). Any other teacher is refused until approved (CLAUDE.md
rules 3 and 10). Outputs are marked SAMPLE for the fixture; real runs are marked by the dataset card.
"""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from pathlib import Path
from typing import Any

from caso_training.data_gen.pairs import Pair, build_pairs
from caso_training.world.generator import generate
from caso_training.world.verifier import verify

REPORTS = Path(__file__).resolve().parents[2] / "reports"
FIXTURE = "fixture"


class EchoFixture:
    """Pipeline test teacher: says the act's content back, capitalised. Not a model."""

    name = "fixture (pipeline test only, not a model)"

    def generate(self, messages: list[dict[str, str]], max_new_tokens: int) -> str:
        user = messages[-1]["content"]
        content = user.split("Conteúdo a comunicar: ", 1)[1].split(".\n", 1)[0]
        return content[:1].upper() + content[1:] + "."


APPROVED_TEACHERS = ("qwen2.5-7b-instruct",)


def make_teacher(name: str) -> Any:
    if name == FIXTURE:
        return EchoFixture()
    if name == APPROVED_TEACHERS[0]:
        from caso_training.data_gen.teacher import QwenTeacher

        return QwenTeacher()
    raise NotImplementedError(
        f"teacher {name!r} is not approved: record it in docs/third_party.md "
        "and get the founder's approval first (CLAUDE.md rules 3 and 10)"
    )


def parse_seeds(text: str) -> list[int]:
    if "-" in text:
        lo, hi = text.split("-", 1)
        return list(range(int(lo), int(hi) + 1))
    return [int(part) for part in text.split(",")]


def run(seeds: list[int], teacher_name: str, rng_seed: int) -> tuple[list[Pair], dict[str, Any]]:
    teacher = make_teacher(teacher_name)
    rng = random.Random(rng_seed)
    pairs: list[Pair] = []
    skipped: list[int] = []
    for seed in seeds:
        spec = generate(seed)
        if not verify(spec).ok:
            skipped.append(seed)
            continue
        pairs.extend(build_pairs(spec, seed, teacher, rng))
    reasons: Counter[str] = Counter()
    for pair in pairs:
        if not pair.accepted:
            reasons.update(issue.split(":", 1)[0] for issue in pair.issues)
    stats: dict[str, Any] = {
        "marker": "SAMPLE",
        "teacher": teacher.name,
        "seeds_requested": len(seeds),
        "seeds_skipped_by_verifier": skipped,
        "pairs_total": len(pairs),
        "pairs_accepted": sum(p.accepted for p in pairs),
        "pass_rate": (sum(p.accepted for p in pairs) / len(pairs)) if pairs else 0.0,
        "rejection_reasons": dict(sorted(reasons.items())),
        "rng_seed": rng_seed,
    }
    return pairs, stats


def write(pairs: list[Pair], stats: dict[str, Any], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    stem = "SAMPLE_phase5_pairs"
    with (out / f"{stem}.jsonl").open("w", encoding="utf-8") as fh:
        for pair in pairs:
            fh.write(json.dumps(pair.to_json(), ensure_ascii=False) + "\n")
    (out / f"{stem}_stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", default="0-4")
    parser.add_argument("--teacher", default=FIXTURE)
    parser.add_argument("--rng-seed", type=int, default=5)
    parser.add_argument("--out", type=Path, default=REPORTS)
    args = parser.parse_args(argv)
    pairs, stats = run(parse_seeds(args.seeds), args.teacher, args.rng_seed)
    write(pairs, stats, args.out)
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
