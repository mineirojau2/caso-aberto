"""Fiscal tests: contradictions are caught, planned lies pass, and each rule has a labelled case."""

from __future__ import annotations

from typing import Any

from hypothesis import given, settings
from hypothesis import strategies as st

from caso_training.world.config import ROOMS
from caso_training.world.fiscal import (
    CLAIM_MISMATCH,
    UNKNOWN_FACT,
    CONTRADICTION,
    LIE_IS_TRUE,
    LIE_WITHOUT_CLAIM,
    SPEAKER_DOES_NOT_KNOW,
    UNPLANNED_LIE,
    Claim,
    Fiscal,
)
from caso_training.world.generator import generate
from caso_training.world.truth import format_time, parse_fact_id

SEEDS = st.integers(min_value=0, max_value=2**31 - 1)


def _act(speaker: str, about: str | None, is_lie: bool) -> dict[str, Any]:
    return {
        "schema_version": "0.1",
        "speaker": speaker,
        "act": "deny" if is_lie else "reveal",
        "about_fact": about,
        "content": "frase de teste",
        "is_lie": is_lie,
        "emotion": {"label": "neutral", "intensity": 0.2},
        "max_words": 30,
    }


def _presence_claim(fact_id: str, room: str | None = None) -> Claim:
    prop = parse_fact_id(fact_id)
    assert prop is not None and prop.who is not None and prop.minutes is not None
    return Claim("presence", prop.who, room or prop.room, format_time(prop.minutes))


def _other_room(room: str) -> str:
    return next(r for r in ROOMS if r != room)


def _truthful_presence_facts(spec: dict[str, Any]) -> list[dict[str, Any]]:
    return [f for f in spec["facts"] if (p := parse_fact_id(f["id"])) and p.kind == "presence"]


@settings(max_examples=150, deadline=None)
@given(SEEDS)
def test_truthful_statements_by_the_person_who_knows_are_accepted(seed: int) -> None:
    spec = generate(seed)
    fiscal = Fiscal(spec)
    for fact in _truthful_presence_facts(spec):
        speaker = fact["known_by"][0]
        act = _act(speaker, fact["id"], is_lie=False)
        assert fiscal.check_act(act, _presence_claim(fact["id"])).accepted, fact["id"]


@settings(max_examples=150, deadline=None)
@given(SEEDS)
def test_planned_lies_are_accepted_and_unplanned_ones_are_not(seed: int) -> None:
    spec = generate(seed)
    fiscal = Fiscal(spec)
    lie = spec["planned_lies"][0]
    prop = parse_fact_id(lie["about"])
    assert prop is not None and prop.room is not None
    false_claim = _presence_claim(lie["about"], _other_room(prop.room))
    assert fiscal.check_act(_act(lie["by"], lie["about"], is_lie=True), false_claim).accepted

    innocent = next(
        c["id"]
        for c in spec["characters"]
        if (c["id"], lie["about"]) not in {(x["by"], x["about"]) for x in spec["planned_lies"]}
    )
    verdict = fiscal.check_act(_act(innocent, lie["about"], is_lie=True), false_claim)
    assert verdict.reason == UNPLANNED_LIE


@settings(max_examples=150, deadline=None)
@given(SEEDS)
def test_contradicting_a_truthful_fact_is_rejected(seed: int) -> None:
    spec = generate(seed)
    fiscal = Fiscal(spec)
    for fact in _truthful_presence_facts(spec):
        speaker = fact["known_by"][0]
        prop = parse_fact_id(fact["id"])
        assert prop is not None and prop.room is not None
        verdict = fiscal.check_act(
            _act(speaker, fact["id"], False), _presence_claim(fact["id"], _other_room(prop.room))
        )
        assert verdict.reason == CONTRADICTION, fact["id"]


@settings(max_examples=100, deadline=None)
@given(SEEDS)
def test_a_true_claim_marked_as_a_lie_is_rejected(seed: int) -> None:
    spec = generate(seed)
    fiscal = Fiscal(spec)
    fact = _truthful_presence_facts(spec)[0]
    verdict = fiscal.check_act(
        _act(fact["known_by"][0], fact["id"], True), _presence_claim(fact["id"])
    )
    assert verdict.reason == LIE_IS_TRUE


@settings(max_examples=100, deadline=None)
@given(SEEDS)
def test_a_person_cannot_truthfully_state_what_they_do_not_know(seed: int) -> None:
    spec = generate(seed)
    fiscal = Fiscal(spec)
    culprit_fact = next(
        f
        for f in spec["facts"]
        if f["known_by"] == [spec["culprit"]]
        and (p := parse_fact_id(f["id"]))
        and p.kind == "presence"
    )
    other = next(c["id"] for c in spec["characters"] if c["id"] != spec["culprit"])
    verdict = fiscal.check_act(
        _act(other, culprit_fact["id"], False), _presence_claim(culprit_fact["id"])
    )
    assert verdict.reason == SPEAKER_DOES_NOT_KNOW


def test_fixed_labelled_set_of_contradictions_is_fully_caught() -> None:
    """A labelled set built by hand: each row is (expected decision, reason, act, claim)."""
    spec = generate(0)
    fiscal = Fiscal(spec)
    liar = spec["planned_lies"][0]
    lie_fact = liar["about"]
    room = parse_fact_id(lie_fact).room  # type: ignore[union-attr]
    labelled = [
        (
            "ACCEPT",
            "",
            _act(liar["by"], lie_fact, True),
            _presence_claim(lie_fact, _other_room(room)),
        ),
        (
            "REJECT",
            CONTRADICTION,
            _act(liar["by"], lie_fact, False),
            _presence_claim(lie_fact, _other_room(room)),
        ),
        ("REJECT", LIE_IS_TRUE, _act(liar["by"], lie_fact, True), _presence_claim(lie_fact, room)),
        ("REJECT", LIE_WITHOUT_CLAIM, _act(liar["by"], lie_fact, True), None),
        ("ACCEPT", "", _act(liar["by"], lie_fact, False), None),
        ("REJECT", UNKNOWN_FACT, _act(liar["by"], None, False), _presence_claim(lie_fact)),
        ("REJECT", CLAIM_MISMATCH, _act(liar["by"], lie_fact, False), Claim("motive", "lia")),
    ]
    for expected, reason, act, claim in labelled:
        verdict = fiscal.check_act(act, claim)
        assert verdict.decision == expected, (act, claim)
        assert verdict.reason == reason
    assert verdict.reason == CLAIM_MISMATCH
