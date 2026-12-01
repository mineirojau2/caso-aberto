"""Case pools for the mind package: verified CaseSpecs from the Phase 3 generator, bucketed.

A pool holds the same number of cases for each (case type, difficulty level). The case types
are the generator's templates (theft, sabotage, disappearance). The generator draws difficulty
from the seed and does not take it as input, so the level is read from each generated spec:
suspects above the minimum, false clues and extra lies. Pools use disjoint seed ranges for
training, validation and test, so a result on the test pool is not measured on training cases.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from caso_training.world.config import SUSPECTS_RANGE
from caso_training.world.generator import generate
from caso_training.world.truth import parse_fact_id
from caso_training.world.verifier import verify

LEVELS: tuple[str, ...] = ("easy", "medium", "hard")
TEMPLATES: tuple[str, ...] = ("theft", "sabotage", "disappearance")
FALSE_CLUE_PREFIX = "clue:false:"
MAX_SEEDS_SCANNED = 20_000


@dataclass(frozen=True)
class PoolCase:
    """One verified generated case with its bucket."""

    seed: int
    template: str
    level: str
    spec: dict[str, Any]


def crime_fact_id(case: dict[str, Any]) -> str:
    """The crime fact the detective must learn to convict: the crime on the solution path."""
    for entry in case["solution_path"]:
        prop = parse_fact_id(str(entry))
        if prop is not None and prop.kind == "crime":
            return str(entry)
    raise ValueError("solution_path has no crime fact")


def difficulty_score(case: dict[str, Any]) -> int:
    """Extra suspects, false clues and extra lies beyond the easiest setting (0 to 6)."""
    suspects = len(case["characters"]) - SUSPECTS_RANGE[0]
    false_clues = sum(1 for clue in case["clues"] if str(clue["id"]).startswith(FALSE_CLUE_PREFIX))
    extra_lies = len(case["planned_lies"]) - 1
    return suspects + false_clues + extra_lies


def level_of(case: dict[str, Any]) -> str:
    score = difficulty_score(case)
    if score <= 2:
        return "easy"
    if score <= 4:
        return "medium"
    return "hard"


def build_pool(seed_start: int, per_bucket: int) -> list[PoolCase]:
    """Verified cases, `per_bucket` for each (template, level), scanning seeds from `seed_start`.

    Raises if a bucket cannot be filled within MAX_SEEDS_SCANNED seeds. Cases that fail the
    verifier are skipped (none do in the Phase 3 batch, but the check is kept here).
    """
    buckets: dict[tuple[str, str], list[PoolCase]] = {
        (t, lv): [] for t in TEMPLATES for lv in LEVELS
    }
    seed = seed_start
    while any(len(v) < per_bucket for v in buckets.values()):
        if seed - seed_start >= MAX_SEEDS_SCANNED:
            missing = [k for k, v in buckets.items() if len(v) < per_bucket]
            raise RuntimeError(f"pool not filled after {MAX_SEEDS_SCANNED} seeds: {missing}")
        spec = generate(seed)
        key = (spec["template"], level_of(spec))
        if verify(spec).ok and len(buckets[key]) < per_bucket:
            buckets[key].append(PoolCase(seed, key[0], key[1], spec))
        seed += 1
    return [case for key in buckets for case in buckets[key]]
