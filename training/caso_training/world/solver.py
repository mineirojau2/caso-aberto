"""Deductive solver: finds out whether the case can be solved from discoverable clues.

It reads only the spec's facts and clues. It never looks at the culprit field, the
timeline or the truth table, so its answer is an independent check of the generator.

Method (elimination):
1. A fact is established when some clue supports it. Every clue is reachable.
2. The crime is established by its scene clue.
3. A character is cleared when an established fact places them in another room at
   the crime time. A character is placed at the scene when an established fact puts
   them in the crime room at that time.
4. The case is solved when exactly one character is not cleared, that character is
   placed at the scene, and their motive is established.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from caso_training.world.truth import Proposition, parse_fact_id


@dataclass(frozen=True)
class Solution:
    """Outcome of ``solve``. ``path`` is a replayable proof, in order."""

    solved: bool
    remaining: frozenset[str]
    path: tuple[str, ...]
    reason: str


def _proof_step(clue_id: str, fact_id: str) -> tuple[str, str]:
    return clue_id, fact_id


def solve(spec: dict[str, Any]) -> Solution:
    """Run elimination over the spec's clues. Returns the solution and its proof path."""
    clue_by_fact: dict[str, str] = {}
    for clue in spec["clues"]:
        for fid in clue["supports"]:
            clue_by_fact.setdefault(fid, clue["id"])
    characters = sorted(c["id"] for c in spec["characters"])
    established = set(clue_by_fact)

    crimes = sorted((fid for fid in established if (p := parse_fact_id(fid)) and p.kind == "crime"))
    if not crimes:
        return Solution(False, frozenset(characters), (), "no_crime")
    crime_prop = parse_fact_id(crimes[0])
    assert crime_prop is not None and crime_prop.room is not None and crime_prop.minutes is not None
    scene_room, crime_t = crime_prop.room, crime_prop.minutes

    placed: dict[str, str] = {}
    cleared: set[str] = set()
    for fid in sorted(established):
        prop = parse_fact_id(fid)
        if prop is None or prop.kind != "presence" or prop.minutes != crime_t:
            continue
        assert prop.who is not None and prop.room is not None
        if prop.room == scene_room:
            placed[prop.who] = fid
        else:
            cleared.add(prop.who)

    path: list[tuple[str, str]] = [_proof_step(clue_by_fact[crimes[0]], crimes[0])]
    for cid in characters:
        if cid in placed or cid in cleared:
            fid = placed.get(cid) or _find_presence(established, cid, crime_t)
            path.append(_proof_step(clue_by_fact[fid], fid))

    remaining = frozenset(c for c in characters if c not in cleared)
    if len(remaining) != 1:
        return Solution(False, remaining, _flatten(path), "ambiguous")
    (suspect,) = remaining
    if suspect not in placed:
        return Solution(False, remaining, _flatten(path), "not_placed")
    motive = f"motive:{suspect}"
    if motive not in established:
        return Solution(False, remaining, _flatten(path), "no_motive")
    path.append(_proof_step(clue_by_fact[motive], motive))
    return Solution(True, remaining, _flatten(path), "")


def _find_presence(established: set[str], who: str, minutes: int) -> str:
    for fid in sorted(established):
        prop: Proposition | None = parse_fact_id(fid)
        if prop and prop.kind == "presence" and prop.who == who and prop.minutes == minutes:
            return fid
    raise LookupError(f"no presence fact for {who} at {minutes}")


def _flatten(steps: list[tuple[str, str]]) -> tuple[str, ...]:
    return tuple(item for pair in steps for item in pair)
