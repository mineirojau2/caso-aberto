"""Independent verifier for a CaseSpec (CLAUDE.md 5.2 and 8, Fase 3).

It proves four things about a spec:
- consistency: the schema holds, references resolve, the timeline is possible;
- truth: each fact in the spec is true in the truth table, and the culprit is the
  only character who was at the scene at the crime time;
- discoverability: each fact lists exactly the clues that support it, and each
  planned lie is about a fact that a clue can contradict;
- solvability: the elimination solver convicts the true culprit, and the proof
  path it reports replays against the clues.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from caso_training.world.config import CRIME_ACTION_PREFIX, MIN_TRAVEL_MINUTES, ROOMS
from caso_training.world.contracts_bridge import validate_spec
from caso_training.world.solver import solve
from caso_training.world.truth import TruthTable, parse_fact_id, parse_time, presence_fact_id

# Failure codes. Stable names: the batch report and the tests rely on them.
SCHEMA = "SCHEMA"
DUPLICATE_ID = "DUPLICATE_ID"
UNKNOWN_REF = "UNKNOWN_REF"
TIMELINE_DUPLICATE = "TIMELINE_DUPLICATE"
TIMELINE_TRAVEL = "TIMELINE_TRAVEL"
CRIME_EVENT = "CRIME_EVENT"
CULPRIT_UNKNOWN = "CULPRIT_UNKNOWN"
CULPRIT_NO_MOTIVE = "CULPRIT_NO_MOTIVE"
CULPRIT_NOT_AT_SCENE = "CULPRIT_NOT_AT_SCENE"
NOT_UNIQUE = "NOT_UNIQUE"
FACT_MALFORMED = "FACT_MALFORMED"
FACT_FALSE = "FACT_FALSE"
CLUE_UNKNOWN_ROOM = "CLUE_UNKNOWN_ROOM"
DISCOVERY_MISMATCH = "DISCOVERY_MISMATCH"
UNSOLVABLE = "UNSOLVABLE"
CULPRIT_CLEARED = "CULPRIT_CLEARED"
PATH_INVALID = "PATH_INVALID"
LIE_NOT_DETECTABLE = "LIE_NOT_DETECTABLE"


@dataclass(frozen=True)
class Failure:
    """One broken rule: a stable code plus a message for people."""

    code: str
    message: str


@dataclass(frozen=True)
class VerifyResult:
    """Outcome of ``verify``. ``ok`` is True only when no rule failed."""

    failures: tuple[Failure, ...] = field(default=())

    @property
    def ok(self) -> bool:
        return not self.failures

    @property
    def codes(self) -> tuple[str, ...]:
        return tuple(sorted({f.code for f in self.failures}))


def _check_references(spec: dict[str, Any], out: list[Failure]) -> None:
    characters = {c["id"] for c in spec["characters"]}
    rooms = set(spec["setting"]["rooms"])
    if len(characters) != len(spec["characters"]):
        out.append(Failure(DUPLICATE_ID, "two characters share an id"))
    if spec["culprit"] not in characters:
        out.append(Failure(CULPRIT_UNKNOWN, f"culprit {spec['culprit']!r} is not a character"))
    for event in spec["timeline"]:
        if event["who"] not in characters or event["where"] not in rooms:
            out.append(
                Failure(UNKNOWN_REF, f"timeline event {event} names an unknown character or room")
            )
    for fact in spec["facts"]:
        for who in fact["known_by"]:
            if who not in characters:
                out.append(Failure(UNKNOWN_REF, f"fact {fact['id']} is known by unknown {who!r}"))
    for clue in spec["clues"]:
        if clue["where"] not in rooms:
            out.append(
                Failure(
                    CLUE_UNKNOWN_ROOM, f"clue {clue['id']} is in unknown room {clue['where']!r}"
                )
            )
    if set(spec["setting"]["rooms"]) - set(ROOMS):
        out.append(Failure(UNKNOWN_REF, "setting uses a room outside the room catalogue"))


def _check_timeline(spec: dict[str, Any], out: list[Failure]) -> None:
    by_who: dict[str, list[tuple[int, str]]] = {}
    for event in spec["timeline"]:
        by_who.setdefault(event["who"], []).append((parse_time(event["t"]), event["where"]))
    for who, events in by_who.items():
        events.sort()
        for (t0, r0), (t1, r1) in zip(events, events[1:], strict=False):
            if t0 == t1:
                out.append(Failure(TIMELINE_DUPLICATE, f"{who} has two events at the same time"))
            elif r0 != r1 and t1 - t0 < MIN_TRAVEL_MINUTES:
                out.append(
                    Failure(
                        TIMELINE_TRAVEL,
                        f"{who} moves from {r0} to {r1} in under {MIN_TRAVEL_MINUTES} min",
                    )
                )


def _check_truth(spec: dict[str, Any], table: TruthTable, out: list[Failure]) -> None:
    crimes = [e for e in spec["timeline"] if e["action"].startswith(CRIME_ACTION_PREFIX)]
    if len(crimes) != 1 or crimes[0]["who"] != spec["culprit"]:
        out.append(
            Failure(CRIME_EVENT, f"expected one crime event by the culprit, found {len(crimes)}")
        )
        return
    scene, crime_t = crimes[0]["where"], parse_time(crimes[0]["t"])
    culprit = spec["culprit"]
    motive = {c["id"]: c["motive"] for c in spec["characters"]}
    if motive[culprit] is None:
        out.append(Failure(CULPRIT_NO_MOTIVE, f"culprit {culprit} has no motive"))
    if table.presence(culprit, crime_t) != scene:
        out.append(Failure(CULPRIT_NOT_AT_SCENE, "culprit is not at the scene at the crime time"))
    at_scene = [c["id"] for c in spec["characters"] if table.presence(c["id"], crime_t) == scene]
    if at_scene != [culprit]:
        out.append(
            Failure(
                NOT_UNIQUE, f"opportunity at the scene holds for {at_scene}, not only the culprit"
            )
        )
    for fact in spec["facts"]:
        value = table.fact_value(fact["id"])
        if value is None:
            out.append(Failure(FACT_MALFORMED, f"fact id {fact['id']!r} does not parse"))
        elif not value:
            out.append(Failure(FACT_FALSE, f"fact {fact['id']} is false in the truth table"))


def _check_discovery(spec: dict[str, Any], out: list[Failure]) -> None:
    fact_ids = {f["id"] for f in spec["facts"]}
    for clue in spec["clues"]:
        for fid in clue["supports"]:
            if fid not in fact_ids:
                out.append(Failure(UNKNOWN_REF, f"clue {clue['id']} supports unknown fact {fid}"))
    for fact in spec["facts"]:
        expected = sorted(c["id"] for c in spec["clues"] if fact["id"] in c["supports"])
        if sorted(fact["discoverable_via"]) != expected:
            out.append(
                Failure(
                    DISCOVERY_MISMATCH,
                    f"fact {fact['id']} lists clues {fact['discoverable_via']}, expected {expected}",
                )
            )


def _check_solvability(spec: dict[str, Any], table: TruthTable, out: list[Failure]) -> None:
    solution = solve(spec)
    culprit = spec["culprit"]
    if culprit not in solution.remaining:
        out.append(Failure(CULPRIT_CLEARED, "the deductive solver clears the true culprit"))
    if not solution.solved or solution.remaining != {culprit}:
        out.append(Failure(UNSOLVABLE, f"solver reason: {solution.reason or 'no unique culprit'}"))
    _check_path(spec, table, out)


def _check_path(spec: dict[str, Any], table: TruthTable, out: list[Failure]) -> None:
    clue_supports = {c["id"]: set(c["supports"]) for c in spec["clues"]}
    fact_ids = {f["id"] for f in spec["facts"]}
    seen_clues: set[str] = set()
    established: set[str] = set()
    for element in spec["solution_path"]:
        if element in clue_supports:
            seen_clues.add(element)
            established |= clue_supports[element]
        elif element in fact_ids:
            if element not in established:
                out.append(
                    Failure(PATH_INVALID, f"path uses {element} before a clue establishes it")
                )
        else:
            out.append(
                Failure(PATH_INVALID, f"path element {element!r} is neither a clue nor a fact")
            )
    culprit = spec["culprit"]
    crime_ids = {f for f in fact_ids if (p := parse_fact_id(f)) and p.kind == "crime"}
    crime = next((e for e in spec["timeline"] if e["action"].startswith(CRIME_ACTION_PREFIX)), None)
    needed = crime_ids | {f"motive:{culprit}"}
    if crime is not None:
        crime_t = parse_time(crime["t"])
        for c in spec["characters"]:
            room = table.presence(c["id"], crime_t)
            if room is not None:
                needed.add(presence_fact_id(c["id"], room, crime_t))
    missing = sorted(needed - set(spec["solution_path"]))
    if missing:
        out.append(Failure(PATH_INVALID, f"path omits required facts {missing}"))


def _check_lies(spec: dict[str, Any], out: list[Failure]) -> None:
    characters = {c["id"] for c in spec["characters"]}
    facts = {f["id"]: f for f in spec["facts"]}
    for lie in spec["planned_lies"]:
        if lie["by"] not in characters:
            out.append(Failure(UNKNOWN_REF, f"lie by unknown character {lie['by']!r}"))
        fact = facts.get(lie["about"])
        if fact is None:
            out.append(Failure(UNKNOWN_REF, f"lie is about unknown fact {lie['about']!r}"))
        elif not fact["discoverable_via"]:
            out.append(
                Failure(LIE_NOT_DETECTABLE, f"lie about {lie['about']} has no clue to expose it")
            )


def verify(spec: dict[str, Any]) -> VerifyResult:
    """Check a CaseSpec dict against every rule. Never raises for bad input."""
    errors = validate_spec(spec)
    if errors:
        return VerifyResult((Failure(SCHEMA, errors[0]),))
    out: list[Failure] = []
    _check_references(spec, out)
    _check_timeline(spec, out)
    if not any(f.code in {UNKNOWN_REF, CULPRIT_UNKNOWN, DUPLICATE_ID} for f in out):
        table = TruthTable(spec)
        _check_truth(spec, table, out)
        _check_discovery(spec, out)
        _check_solvability(spec, table, out)
        _check_lies(spec, out)
    return VerifyResult(tuple(out))
