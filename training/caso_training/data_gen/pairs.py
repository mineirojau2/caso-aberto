"""Build one training pair from a Phase 3 case and a teacher (CLAUDE.md 8, Fase 5).

The pair's input is exactly the Boca prompt (chat messages), so the distilled model sees
at train time the same format the Boca v0 sees at run time. The target is one teacher
line that passed the filters. Pairs that fail every attempt are kept as rejections, so
the rejection counts are reported, not hidden.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

from caso_training.data_gen.filters import check_line
from caso_training.data_gen.sheets import varied_sheet
from caso_training.dialogue.boca import Generator, build_messages
from caso_training.dialogue.policy_rules import MAX_WORDS, choose_act, suspect_questions
from caso_training.world.fiscal import Fiscal

MAX_ATTEMPTS = 3
MAX_NEW_TOKENS = 80
PAIR_VERSION = "0.1"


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
        }


def build_pairs(
    spec: dict[str, Any],
    seed: int,
    teacher: Generator,
    rng: random.Random,
) -> list[Pair]:
    """One pair per suspect question of one verified case. Deterministic given ``rng``."""
    fiscal = Fiscal(spec)
    case_id = f"case{seed:05d}"
    pairs: list[Pair] = []
    history: list[str] = []
    for index, question in enumerate(suspect_questions(spec)):
        decision = choose_act(spec, question)
        character = next(c for c in spec["characters"] if c["id"] == question.who)
        sheet = varied_sheet(character, rng)
        messages = build_messages(sheet, decision.act, question, MAX_WORDS)
        if history:
            messages[-1]["content"] += "\nPerguntas anteriores: " + " | ".join(history)
        target, accepted, attempts, issues = _teach(
            spec, fiscal, teacher, messages, decision.act, decision.claim
        )
        pairs.append(
            Pair(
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
            )
        )
        history.append(question.text())
    return pairs


def _teach(
    spec: dict[str, Any],
    fiscal: Fiscal,
    teacher: Generator,
    messages: list[dict[str, str]],
    act: dict[str, Any],
    claim: Any,
) -> tuple[str | None, bool, int, list[str]]:
    last_issues: list[str] = []
    for attempt in range(1, MAX_ATTEMPTS + 1):
        line = teacher.generate(messages, MAX_NEW_TOKENS)
        result = check_line(spec, fiscal, act, claim, line)
        if result.accepted:
            return line.strip(), True, attempt, []
        last_issues = list(result.issues)
    return None, False, MAX_ATTEMPTS, last_issues
