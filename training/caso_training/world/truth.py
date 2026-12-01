"""Truth table: the only source of facts for the game (CLAUDE.md 5.2).

Fact ids encode their proposition, so the verifier and the fiscal never parse
Portuguese statements:

    crime:<room>@<HH:MM>          the crime happened in <room> at that time
    at:<who>:<room>@<HH:MM>       <who> was in <room> at that time
    motive:<who>                  <who> has the motive given in the character sheet
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from caso_training.world.config import CRIME_ACTION_PREFIX

_TIME_RE = re.compile(r"^(?P<h>\d{2}):(?P<m>\d{2})$")
_CRIME_RE = re.compile(r"^crime:(?P<room>[a-z0-9_]+)@(?P<t>\d{2}:\d{2})$")
_AT_RE = re.compile(r"^at:(?P<who>[a-z0-9_]+):(?P<room>[a-z0-9_]+)@(?P<t>\d{2}:\d{2})$")
_MOTIVE_RE = re.compile(r"^motive:(?P<who>[a-z0-9_]+)$")


def parse_time(text: str) -> int:
    """Return minutes since midnight for an ``HH:MM`` string."""
    match = _TIME_RE.match(text)
    if match is None or int(match["h"]) > 23 or int(match["m"]) > 59:
        raise ValueError(f"bad time: {text!r}")
    return int(match["h"]) * 60 + int(match["m"])


def format_time(minutes: int) -> str:
    """Return the ``HH:MM`` string for minutes since midnight."""
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


@dataclass(frozen=True)
class Proposition:
    """A proposition a fact id stands for."""

    kind: str  # "crime", "presence" or "motive"
    who: str | None
    room: str | None
    minutes: int | None


def parse_fact_id(fact_id: str) -> Proposition | None:
    """Return the proposition for a fact id, or None when the id is malformed."""
    if match := _CRIME_RE.match(fact_id):
        return Proposition("crime", None, match["room"], parse_time(match["t"]))
    if match := _AT_RE.match(fact_id):
        return Proposition("presence", match["who"], match["room"], parse_time(match["t"]))
    if match := _MOTIVE_RE.match(fact_id):
        return Proposition("motive", match["who"], None, None)
    return None


def crime_fact_id(room: str, minutes: int) -> str:
    return f"crime:{room}@{format_time(minutes)}"


def presence_fact_id(who: str, room: str, minutes: int) -> str:
    return f"at:{who}:{room}@{format_time(minutes)}"


def motive_fact_id(who: str) -> str:
    return f"motive:{who}"


class TruthTable:
    """Evaluates propositions against a CaseSpec's timeline and characters."""

    def __init__(self, spec: dict[str, Any]) -> None:
        self._events: dict[str, list[tuple[int, str, str]]] = {}
        for event in spec["timeline"]:
            entry = (parse_time(event["t"]), event["where"], event["action"])
            self._events.setdefault(event["who"], []).append(entry)
        for entries in self._events.values():
            entries.sort()
        self._motive: dict[str, bool] = {
            c["id"]: c["motive"] is not None for c in spec["characters"]
        }
        self._crimes: list[tuple[int, str, str]] = [
            (parse_time(e["t"]), e["where"], e["who"])
            for e in spec["timeline"]
            if e["action"].startswith(CRIME_ACTION_PREFIX)
        ]

    def presence(self, who: str, minutes: int) -> str | None:
        """Room where ``who`` is at ``minutes``, or None before their first event."""
        room: str | None = None
        for t, where, _action in self._events.get(who, []):
            if t <= minutes:
                room = where
        return room

    def holds(self, prop: Proposition) -> bool:
        """Truth value of a parsed proposition."""
        if prop.kind == "crime":
            return any(t == prop.minutes and room == prop.room for t, room, _who in self._crimes)
        if prop.kind == "presence" and prop.who is not None and prop.minutes is not None:
            return self.presence(prop.who, prop.minutes) == prop.room
        if prop.kind == "motive" and prop.who is not None:
            return self._motive.get(prop.who, False)
        return False

    def fact_value(self, fact_id: str) -> bool | None:
        """Truth value of a fact id, or None when the id is malformed."""
        prop = parse_fact_id(fact_id)
        return None if prop is None else self.holds(prop)
