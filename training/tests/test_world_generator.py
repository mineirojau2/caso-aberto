"""Property tests for the symbolic generator (CLAUDE.md section 8, Fase 3)."""

from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from caso_training.contracts import validate
from caso_training.world.config import TEMPLATE_ORDER, Difficulty
from caso_training.world.generator import generate
from caso_training.world.verifier import verify

SEEDS = st.integers(min_value=0, max_value=2**31 - 1)


@settings(max_examples=400, deadline=None)
@given(SEEDS)
def test_every_seed_gives_a_verified_case(seed: int) -> None:
    spec = generate(seed)
    assert validate("CaseSpec", spec) == []
    result = verify(spec)
    assert result.ok, result.failures


@settings(max_examples=100, deadline=None)
@given(SEEDS)
def test_same_seed_gives_the_same_case(seed: int) -> None:
    assert generate(seed) == generate(seed)


@settings(max_examples=200, deadline=None)
@given(SEEDS)
def test_culprit_is_the_only_one_with_opportunity_and_motive(seed: int) -> None:
    spec = generate(seed)
    culprit = spec["culprit"]
    motive = {c["id"]: c["motive"] for c in spec["characters"]}
    assert motive[culprit] is not None
    crime = next(e for e in spec["timeline"] if e["action"].startswith("crime: "))
    others_at_scene = [
        e["who"]
        for e in spec["timeline"]
        if e["who"] != culprit and e["where"] == crime["where"] and e["t"] == crime["t"]
    ]
    assert others_at_scene == []


def test_all_templates_and_difficulty_ranges_are_used() -> None:
    specs = [generate(seed) for seed in range(300)]
    assert {s["template"] for s in specs} == set(TEMPLATE_ORDER)
    assert {len(s["characters"]) for s in specs} == {3, 4, 5}
    assert {len(s["planned_lies"]) for s in specs} >= {1, 2}


def test_difficulty_outside_range_is_rejected() -> None:
    with pytest.raises(ValueError):
        Difficulty(suspects=2, false_clues=0, extra_lies=0)
    with pytest.raises(ValueError):
        Difficulty(suspects=3, false_clues=3, extra_lies=0)
