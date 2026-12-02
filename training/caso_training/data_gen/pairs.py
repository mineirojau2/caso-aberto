"""Build one training pair from a Phase 3 case and a teacher (CLAUDE.md 8, Fase 5).

The pair's input is exactly the Boca prompt (chat messages), so the distilled model sees
at train time the same format the Boca v0 sees at run time. The target is one teacher
line that passed the filters. Pairs that fail every attempt are kept as rejections, so
the rejection counts are reported, not hidden.

Every attempt is logged in ``attempt_log`` with the raw line the teacher wrote and the
reasons it was discarded (or ``accepted`` true), so a run can show each line, kept or not.
"""

from __future__ import annotations

import random
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

from caso_training.data_gen.filters import check_line
from caso_training.data_gen.sheets import varied_sheet
from caso_training.dialogue.boca import Generator, build_messages
from caso_training.dialogue.policy_rules import MAX_WORDS, choose_act, suspect_questions
from caso_training.world.fiscal import Fiscal

MAX_ATTEMPTS = 2
MAX_NEW_TOKENS = 80
PAIR_VERSION = "0.3"
# Issues that a second try can fix by naming the missing room or time in the prompt. Any other
# rejection is not retried: the teacher is greedy, so the same input would give the same line.
RETRY_ISSUES = frozenset({"TIME_MISSING", "ROOM_MISSING", "PT_ARTICLE"})


@dataclass(frozen=True)
class Pair:
    pair_id: str
    case_id: str
    seed: int
    speaker: str
    act: dict[str, Any]
    messages: list[dict[str, str]]
    target: str | None
    accepted: bool
    attempts: int
    issues: list[str]
    teacher: str
    attempt_log: list[dict[str, Any]] = field(default_factory=list)

    def to_json(self) -> dict[str, Any]:
        return {
            "pair_version": PAIR_VERSION,
            "pair_id": self.pair_id,
            "case_id": self.case_id,
            "seed": self.seed,
            "speaker": self.speaker,
            "act": self.act,
            "messages": self.messages,
            "target": self.target,
            "accepted": self.accepted,
            "attempts": self.attempts,
            "issues": self.issues,
            "teacher": self.teacher,
            "attempt_log": self.attempt_log,
        }


def iter_pairs(
    spec: dict[str, Any],
    seed: int,
    teacher: Generator,
    rng: random.Random,
) -> Iterator[Pair]:
    """Yield one pair per suspect question of one verified case, as each one is finished."""
    fiscal = Fiscal(spec)
    case_id = f"case{seed:05d}"
    history: list[str] = []
    for index, question in enumerate(suspect_questions(spec)):
        decision = choose_act(spec, question)
        character = next(c for c in spec["characters"] if c["id"] == question.who)
        sheet = varied_sheet(character, rng)
        messages = build_messages(sheet, decision.act, question, MAX_WORDS)
        if history:
            messages[-1]["content"] += "\nPerguntas anteriores: " + " | ".join(history)
        target, accepted, attempts, issues, log = _teach(
            spec, fiscal, teacher, messages, decision.act, decision.claim
        )
        yield Pair(
            pair_id=f"{case_id}-{index:02d}",
            case_id=case_id,
            seed=seed,
            speaker=question.who,
            act=decision.act,
            messages=messages,
            target=target,
            accepted=accepted,
            attempts=attempts,
            issues=issues,
            teacher=teacher.name,
            attempt_log=log,
        )
        history.append(question.text())


def build_pairs(
    spec: dict[str, Any],
    seed: int,
    teacher: Generator,
    rng: random.Random,
) -> list[Pair]:
    """One pair per suspect question of one verified case. Deterministic given ``rng``."""
    return list(iter_pairs(spec, seed, teacher, rng))


def _required_phrase(claim: Any) -> str:
    """What the teacher must say for this act, as plain words (room with spaces, HH:MM time)."""
    if claim is None:
        return ""
    room = str(claim.room or "").replace("_", " ")
    return f"'{room}' e o horário '{claim.t}'" if room else f"o horário '{claim.t}'"


def _teacher_messages(messages: list[dict[str, str]], claim: Any, note: str = "") -> list[dict[str, str]]:
    """The chat the teacher sees: the stored input plus one required-content line.

    The stored pair keeps the Boca prompt unchanged, so the distilled model still learns from the
    same input format. Only the teacher gets the reminder.
    """
    if claim is None:
        rule = "Regra obrigatória: não diga nenhum lugar nem horário."
    else:
        rule = (
            f"Regra obrigatória: a fala precisa dizer {_required_phrase(claim)}, "
            "com o horário escrito como HH:MM, precedido da palavra 'às'."
        )
    extra = "\n" + rule + ("\n" + note if note else "")
    teacher_messages = [dict(m) for m in messages]
    teacher_messages[-1]["content"] += extra
    return teacher_messages


def _correction(issues: list[str], claim: Any, previous: str) -> str:
    """Second-try note: name what was missing in the rejected line, so the input changes."""
    missing = []
    if "ROOM_MISSING" in issues:
        missing.append("não disse o lugar")
    if "TIME_MISSING" in issues:
        missing.append("não disse o horário")
    if "PT_ARTICLE" in issues:
        missing.append("escreveu 'Ós' em vez de 'às' antes do horário")
    return (
        f"A fala anterior ({previous!r}) foi recusada porque {' e '.join(missing)}. "
        f"Refaça a fala e diga {_required_phrase(claim)}."
    )


def _teach(
    spec: dict[str, Any],
    fiscal: Fiscal,
    teacher: Generator,
    messages: list[dict[str, str]],
    act: dict[str, Any],
    claim: Any,
) -> tuple[str | None, bool, int, list[str], list[dict[str, Any]]]:
    last_issues: list[str] = []
    log: list[dict[str, Any]] = []
    note = ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        line = teacher.generate(_teacher_messages(messages, claim, note), MAX_NEW_TOKENS)
        result = check_line(spec, fiscal, act, claim, line)
        log.append(
            {
                "attempt": attempt,
                "line": line,
                "accepted": result.accepted,
                "issues": list(result.issues),
            }
        )
        if result.accepted:
            return line.strip(), True, attempt, [], log
        last_issues = list(result.issues)
        if attempt == MAX_ATTEMPTS or not RETRY_ISSUES.intersection(last_issues):
            break
        note = _correction(last_issues, claim, line.strip())
    return None, False, len(log), last_issues, log
