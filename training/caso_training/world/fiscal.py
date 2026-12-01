"""Fiscal: checks what a character says against the truth table and the planned lies.

A line of dialogue is not free text here. The Boca (a later phase) must send a
structured ``Claim`` together with each ``DialogAct``. The fiscal then decides:

- ACCEPT: the claim is true and the act is not a lie, or the claim is false and
  the speaker planned that lie (CLAUDE.md rule 6: lies exist only inside the fiction);
- REJECT: anything else. The reason names the rule that broke, so the Boca can
  regenerate the line.

A claim may be false, so it is not required to be a fact of the case. It must
concern the same subject and time as the act's ``about_fact``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from caso_training.contracts import validate
from caso_training.world.truth import (
    Proposition,
    TruthTable,
    parse_fact_id,
    parse_time,
)

ACCEPT = "ACCEPT"
REJECT = "REJECT"

# Reasons for REJECT. The Boca and the tests match on these names.
SCHEMA = "SCHEMA"
UNKNOWN_SPEAKER = "UNKNOWN_SPEAKER"
UNKNOWN_FACT = "UNKNOWN_FACT"
CLAIM_MISMATCH = "CLAIM_MISMATCH"
CONTRADICTION = "CONTRADICTION"
UNPLANNED_LIE = "UNPLANNED_LIE"
LIE_IS_TRUE = "LIE_IS_TRUE"
LIE_WITHOUT_CLAIM = "LIE_WITHOUT_CLAIM"
SPEAKER_DOES_NOT_KNOW = "SPEAKER_DOES_NOT_KNOW"


@dataclass(frozen=True)
class Claim:
    """A checkable statement: a person was in a room at a time, or has a motive.

    ``kind`` is 'presence' (room and t are set) or 'motive' (only who is set).
    """

    kind: str
    who: str
    room: str | None = None
    t: str | None = None

    def proposition(self) -> Proposition | None:
        """The claim as a proposition, or None if it is malformed."""
        if self.kind == "motive":
            return Proposition("motive", self.who, None, None)
        if self.kind == "presence" and self.room is not None and self.t is not None:
            try:
                return Proposition("presence", self.who, self.room, parse_time(self.t))
            except ValueError:
                return None
        return None


@dataclass(frozen=True)
class Verdict:
    """Decision on one line. ``reason`` is empty on ACCEPT."""

    decision: str
    reason: str = ""

    @property
    def accepted(self) -> bool:
        return self.decision == ACCEPT


class Fiscal:
    """Checks dialogue against one CaseSpec. Build one per case."""

    def __init__(self, spec: dict[str, Any]) -> None:
        self._table = TruthTable(spec)
        self._facts = {f["id"]: f for f in spec["facts"]}
        self._characters = {c["id"] for c in spec["characters"]}
        self._planned = {(lie["by"], lie["about"]) for lie in spec["planned_lies"]}

    def claim_value(self, claim: Claim) -> bool | None:
        """Truth of a claim, or None when the claim is malformed."""
        prop = claim.proposition()
        return None if prop is None else self._table.holds(prop)

    def check_act(self, act: dict[str, Any], claim: Claim | None) -> Verdict:
        """Decide whether one DialogAct, with its structured claim, may be said."""
        if validate("DialogAct", act):
            return Verdict(REJECT, SCHEMA)
        speaker = act["speaker"]
        if speaker not in self._characters:
            return Verdict(REJECT, UNKNOWN_SPEAKER)
        if claim is None:
            return Verdict(REJECT, LIE_WITHOUT_CLAIM) if act["is_lie"] else Verdict(ACCEPT)

        about = act["about_fact"]
        if about is None or about not in self._facts:
            return Verdict(REJECT, UNKNOWN_FACT)
        subject = parse_fact_id(about)
        prop = claim.proposition()
        if subject is None or prop is None:
            return Verdict(REJECT, CLAIM_MISMATCH)
        if prop.who != subject.who or prop.kind != subject.kind:
            return Verdict(REJECT, CLAIM_MISMATCH)
        if subject.kind == "presence" and prop.minutes != subject.minutes:
            return Verdict(REJECT, CLAIM_MISMATCH)

        value = self._table.holds(prop)
        if act["is_lie"]:
            if value:
                return Verdict(REJECT, LIE_IS_TRUE)
            if (speaker, about) not in self._planned:
                return Verdict(REJECT, UNPLANNED_LIE)
            return Verdict(ACCEPT)
        if not value:
            return Verdict(REJECT, CONTRADICTION)
        if speaker not in self._facts[about]["known_by"]:
            return Verdict(REJECT, SPEAKER_DOES_NOT_KNOW)
        return Verdict(ACCEPT)
