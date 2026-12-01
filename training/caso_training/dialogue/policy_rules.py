"""Rule-based Mente for Phase 4: chooses a DialogAct for each detective question.

The learned policy comes in Phase 6. These rules only read the truth table and the
planned lies, so every act they choose is checkable by the fiscal:

- the character knows the fact and has no planned lie about it -> ``reveal`` with the true room;
- the character has a planned lie about the fact -> ``deny`` with a different room (is_lie true);
- the character does not know the fact -> ``deflect`` with no claim.

Beliefs about the player are not used yet (the belief tracker is a Phase 6 module).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from caso_training.world.config import CRIME_ACTION_PREFIX
from caso_training.world.fiscal import Claim
from caso_training.world.truth import TruthTable, format_time, parse_time, presence_fact_id

MAX_WORDS = 30


@dataclass(frozen=True)
class Question:
    """The detective asks ``who`` where they were at ``minutes``."""

    who: str
    minutes: int

    def text(self) -> str:
        return f"Onde você estava às {format_time(self.minutes)}?"


@dataclass(frozen=True)
class Decision:
    """A DialogAct document (schema 0.1) and the structured claim the fiscal checks."""

    act: dict[str, Any]
    claim: Claim | None


def crime_minutes(spec: dict[str, Any]) -> int:
    """Time of the crime, read from the timeline."""
    for event in spec["timeline"]:
        if str(event["action"]).startswith(CRIME_ACTION_PREFIX):
            return parse_time(event["t"])
    raise ValueError("case has no crime event")


def suspect_questions(spec: dict[str, Any]) -> list[Question]:
    """Fixed interrogation script: every character is asked about the crime time."""
    minutes = crime_minutes(spec)
    return [Question(c["id"], minutes) for c in spec["characters"]]


def alternative_room(spec: dict[str, Any], room: str) -> str:
    """First room of the setting that differs from ``room`` (deterministic)."""
    for candidate in spec["setting"]["rooms"]:
        if candidate != room:
            return str(candidate)
    raise ValueError("setting needs at least two rooms for a lie")


def _act(
    speaker: str,
    act: str,
    about: str | None,
    content: str,
    is_lie: bool,
    label: str,
    intensity: float,
) -> dict[str, Any]:
    return {
        "schema_version": "0.1",
        "speaker": speaker,
        "act": act,
        "about_fact": about,
        "content": content,
        "is_lie": is_lie,
        "emotion": {"label": label, "intensity": intensity},
        "style_hints": [],
        "max_words": MAX_WORDS,
    }


def choose_act(spec: dict[str, Any], question: Question) -> Decision:
    """Mente rules: one DialogAct for one question, derived only from the case."""
    table = TruthTable(spec)
    who, minutes = question.who, question.minutes
    room = table.presence(who, minutes)
    facts = {f["id"]: f for f in spec["facts"]}
    planned = {(lie["by"], lie["about"]) for lie in spec["planned_lies"]}

    if room is None:
        act = _act(who, "deflect", None, "Não me lembro bem disso.", False, "neutral", 0.3)
        return Decision(act, None)
    fact_id = presence_fact_id(who, room, minutes)
    if fact_id not in facts:
        act = _act(who, "deflect", None, "Não me lembro bem disso.", False, "neutral", 0.3)
        return Decision(act, None)

    time_text = format_time(minutes)
    if (who, fact_id) in planned:
        lie_room = alternative_room(spec, room)
        content = f"estava em {lie_room.replace('_', ' ')} às {time_text}"
        act = _act(who, "deny", fact_id, content, True, "nervous", 0.6)
        return Decision(act, Claim("presence", who, lie_room, time_text))

    if who in facts[fact_id]["known_by"]:
        content = f"estava em {room.replace('_', ' ')} às {time_text}"
        act = _act(who, "reveal", fact_id, content, False, "calm", 0.2)
        return Decision(act, Claim("presence", who, room, time_text))

    act = _act(who, "deflect", fact_id, "Não sei dizer com certeza.", False, "neutral", 0.3)
    return Decision(act, None)
