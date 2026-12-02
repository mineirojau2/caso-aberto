"""Teacher prompt and retry policy for required room and time (Phase 5, TIME_MISSING fix)."""

from __future__ import annotations

import random
import re

from caso_training.data_gen.pairs import MAX_ATTEMPTS, build_pairs
from caso_training.world.generator import generate
from caso_training.world.verifier import verify

_REQUIRED = re.compile(r"dizer '(?P<room>[^']+)' e o horário '(?P<t>\d\d:\d\d)'")


class DropsTimeOnce:
    """Writes the required room but drops the time on its first try, then includes it.

    The second try is only shown after a correction note, so this shows the retry path.
    """

    name = "drops-time-once (tests only)"

    def __init__(self) -> None:
        self.seen: list[str] = []

    def generate(self, messages: list[dict[str, str]], max_new_tokens: int) -> str:
        content = messages[-1]["content"]
        self.seen.append(content)
        match = _REQUIRED.search(content)
        assert match is not None, "teacher must be told the room and time"
        room = match["room"]
        if "não disse o horário" not in content:
            return f"Estava no {room}."
        return f"Estava no {room} às {match['t']}."


class AlwaysTooShort:
    name = "too-short (tests only)"

    def __init__(self) -> None:
        self.calls = 0

    def generate(self, messages: list[dict[str, str]], max_new_tokens: int) -> str:
        self.calls += 1
        return "Sim."


def _spec() -> dict[str, object]:
    spec = generate(0)
    assert verify(spec).ok
    return spec


def test_teacher_is_told_the_room_and_time_and_pairs_are_accepted() -> None:
    pairs = build_pairs(_spec(), 0, DropsTimeOnce(), random.Random(1))
    assert pairs
    assert sum(p.accepted for p in pairs) == len(pairs)


def test_stored_input_is_the_boca_prompt_without_the_reminder() -> None:
    pairs = build_pairs(_spec(), 0, DropsTimeOnce(), random.Random(1))
    for pair in pairs:
        assert "Regra obrigatória" not in pair.messages[-1]["content"]
        assert "não disse" not in pair.messages[-1]["content"]


def test_second_try_names_the_missing_time_and_changes_the_input() -> None:
    teacher = DropsTimeOnce()
    pairs = build_pairs(_spec(), 0, teacher, random.Random(1))
    retried = [p for p in pairs if p.attempts == 2]
    assert retried, "the time-dropping teacher should force at least one second try"
    assert any("não disse o horário" in c for c in teacher.seen)
    assert all(p.accepted for p in retried)


def test_retries_are_capped_at_max_attempts() -> None:
    assert MAX_ATTEMPTS == 2
    teacher = AlwaysTooShort()
    pairs = build_pairs(_spec(), 0, teacher, random.Random(1))
    assert all(p.attempts <= MAX_ATTEMPTS for p in pairs)
    assert all(not p.accepted for p in pairs)
    assert teacher.calls == sum(p.attempts for p in pairs)



def test_capital_o_before_a_time_is_rejected_as_pt_article() -> None:
    from caso_training.data_gen.filters import PT_ARTICLE, check_line
    from caso_training.world.fiscal import Claim, Fiscal

    spec = _spec()
    act = build_pairs(spec, 0, DropsTimeOnce(), random.Random(1))[0].act
    room = spec["setting"]["rooms"][0].replace("_", " ")
    claim = Claim("presence", act["speaker"], spec["setting"]["rooms"][0], "19:30")
    fiscal = Fiscal(spec)
    bad = check_line(spec, fiscal, act, claim, f"Estava no {room} Ós 19:30.")
    good = check_line(spec, fiscal, act, claim, f"Estava no {room} às 19:30.")
    assert PT_ARTICLE in bad.issues
    assert PT_ARTICLE not in good.issues


def test_decomposed_accent_before_a_time_is_also_rejected() -> None:
    import unicodedata

    from caso_training.data_gen.filters import PT_ARTICLE, check_line
    from caso_training.world.fiscal import Claim, Fiscal

    spec = _spec()
    act = build_pairs(spec, 0, DropsTimeOnce(), random.Random(1))[0].act
    room = spec["setting"]["rooms"][0]
    claim = Claim("presence", act["speaker"], room, "19:30")
    decomposed = unicodedata.normalize("NFD", f"Estava Ós 19:30 no {room.replace('_', ' ')}.")
    result = check_line(spec, Fiscal(spec), act, claim, decomposed)
    assert PT_ARTICLE in result.issues
