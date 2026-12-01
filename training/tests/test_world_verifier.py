"""Mutation tests: a broken case must fail the verifier with the right code.

The generator always produces valid cases, so these tests are what shows the
verifier actually catches the errors it is meant to catch.
"""

from __future__ import annotations

import copy
from typing import Any

from hypothesis import given, settings
from hypothesis import strategies as st

from caso_training.world.verifier import verify
from caso_training.world.generator import generate
from caso_training.world.config import CRIME_ACTION_PREFIX
from caso_training.world.truth import parse_time, format_time


def crime_minutes(spec: dict[str, Any]) -> int:
    """Minutes of the crime event in a spec."""
    event = next(e for e in spec["timeline"] if e["action"].startswith(CRIME_ACTION_PREFIX))
    return parse_time(event["t"])


def drop_clue(spec: dict[str, Any], clue_id: str) -> dict[str, Any]:
    """Return a copy of ``spec`` with one clue removed everywhere, consistently."""
    out = copy.deepcopy(spec)
    out["clues"] = [c for c in out["clues"] if c["id"] != clue_id]
    for fact in out["facts"]:
        fact["discoverable_via"] = [c for c in fact["discoverable_via"] if c != clue_id]
    return out


SEEDS = st.integers(min_value=0, max_value=2**31 - 1)


def _alibi_fact(spec: dict[str, Any]) -> dict[str, Any]:
    culprit = spec["culprit"]
    return next(
        f
        for f in spec["facts"]
        if f["id"].startswith("at:")
        and f"at:{culprit}:" not in f["id"]
        and f["id"].endswith(f"@{format_time(crime_minutes(spec))}")
    )


@settings(max_examples=150, deadline=None)
@given(SEEDS)
def test_removing_the_culprit_trace_makes_the_case_unsolvable(seed: int) -> None:
    spec = generate(seed)
    broken = drop_clue(spec, "clue:trace")
    codes = verify(broken).codes
    assert "UNSOLVABLE" in codes


@settings(max_examples=150, deadline=None)
@given(SEEDS)
def test_innocent_alibi_removed_makes_the_case_ambiguous(seed: int) -> None:
    spec = generate(seed)
    innocents = [c["id"] for c in spec["characters"] if c["id"] != spec["culprit"]]
    broken = drop_clue(spec, f"clue:alibi:{innocents[0]}")
    assert "UNSOLVABLE" in verify(broken).codes


@settings(max_examples=150, deadline=None)
@given(SEEDS)
def test_second_person_at_the_scene_breaks_uniqueness(seed: int) -> None:
    spec = generate(seed)
    broken = copy.deepcopy(spec)
    crime_room = next(
        e["where"] for e in spec["timeline"] if e["action"].startswith(CRIME_ACTION_PREFIX)
    )
    innocent = next(c["id"] for c in spec["characters"] if c["id"] != spec["culprit"])
    for event in broken["timeline"]:
        if event["who"] == innocent and event["action"] == "fica no mesmo lugar":
            event["where"] = crime_room
    codes = verify(broken).codes
    assert "NOT_UNIQUE" in codes


@settings(max_examples=100, deadline=None)
@given(SEEDS)
def test_impossible_travel_is_caught(seed: int) -> None:
    spec = generate(seed)
    broken = copy.deepcopy(spec)
    culprit = spec["culprit"]
    crime_t = crime_minutes(spec)
    crime_room = next(
        e["where"] for e in spec["timeline"] if e["action"].startswith(CRIME_ACTION_PREFIX)
    )
    other = next(r for r in spec["setting"]["rooms"] if r != crime_room)
    broken["timeline"].append(
        {"t": format_time(crime_t - 1), "who": culprit, "where": other, "action": "corre"}
    )
    assert other != crime_room
    assert "TIMELINE_TRAVEL" in verify(broken).codes


@settings(max_examples=100, deadline=None)
@given(SEEDS)
def test_culprit_without_motive_is_caught(seed: int) -> None:
    spec = generate(seed)
    broken = copy.deepcopy(spec)
    for c in broken["characters"]:
        if c["id"] == spec["culprit"]:
            c["motive"] = None
    assert "CULPRIT_NO_MOTIVE" in verify(broken).codes


@settings(max_examples=100, deadline=None)
@given(SEEDS)
def test_lie_that_no_clue_can_expose_is_caught(seed: int) -> None:
    spec = generate(seed)
    lie = spec["planned_lies"][0]["about"]
    broken = copy.deepcopy(spec)
    for fact in broken["facts"]:
        if fact["id"] == lie:
            for clue_id in list(fact["discoverable_via"]):
                broken = drop_clue(broken, clue_id)
    assert "LIE_NOT_DETECTABLE" in verify(broken).codes


@settings(max_examples=100, deadline=None)
@given(SEEDS)
def test_solution_path_that_skips_the_motive_is_invalid(seed: int) -> None:
    spec = generate(seed)
    broken = copy.deepcopy(spec)
    broken["solution_path"] = [e for e in broken["solution_path"] if not e.startswith("motive:")]
    broken["solution_path"] = broken["solution_path"] or ["clue:scene"]
    assert "PATH_INVALID" in verify(broken).codes


@settings(max_examples=100, deadline=None)
@given(SEEDS)
def test_fact_claiming_a_false_location_is_caught(seed: int) -> None:
    spec = generate(seed)
    broken = copy.deepcopy(spec)
    innocent_fact = _alibi_fact(broken)
    crime_room = next(
        e["where"] for e in spec["timeline"] if e["action"].startswith(CRIME_ACTION_PREFIX)
    )
    old_room = innocent_fact["id"].split(":")[2].split("@")[0]
    new_id = innocent_fact["id"].replace(f":{old_room}@", f":{crime_room}@")
    if new_id == innocent_fact["id"]:
        return
    innocent_fact["id"] = new_id
    assert {"FACT_FALSE", "DISCOVERY_MISMATCH", "UNKNOWN_REF"} & set(verify(broken).codes)


def test_schema_violation_is_reported_first() -> None:
    spec = generate(1)
    broken = copy.deepcopy(spec)
    broken["template"] = "unknown_template"
    assert verify(broken).codes == ("SCHEMA",)


def test_time_helpers_round_trip() -> None:
    assert parse_time("19:05") == 19 * 60 + 5
    assert format_time(parse_time("23:59")) == "23:59"
