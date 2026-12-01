"""Text dialogue loop: Mundo -> Mente (rules) -> Boca -> fiscal, one TurnRecord per turn.

Per turn:
1. the Mente chooses a DialogAct and its claim (policy_rules);
2. the fiscal checks act + claim (must accept: the rules only pick checkable acts);
3. the Boca writes a line; the text is checked against the act (rooms, times, length,
   persona breaks). A line that fails is regenerated, up to MAX_ATTEMPTS in total;
4. if every attempt fails, a template line is used and the turn is marked fallback.

The TurnRecord (schema 0.1) holds only the schema fields. Diagnostics stay in TurnDiagnostics.
"""

from __future__ import annotations

import re
import time
import unicodedata
from dataclasses import dataclass, field
from typing import Any

from caso_training.contracts import validate
from caso_training.dialogue.boca import Generator, build_messages, sheet_for, timed_generate
from caso_training.dialogue.policy_rules import MAX_WORDS, Decision, Question, choose_act
from caso_training.world.fiscal import ACCEPT, Claim, Fiscal

MAX_ATTEMPTS = 3
META_TERMS = ("modelo de linguagem", "assistente", "inteligência artificial", "como uma ia")
# Issue codes that count as a factual contradiction in the text.
FACTUAL_ISSUES = frozenset({"ROOM_MISSING", "ROOM_MISMATCH", "TIME_MISSING", "TIME_MISMATCH"})
_TIME_RE = re.compile(r"\b(\d{1,2})\s*(?::|h)\s*(\d{2})\b")


def _norm(text: str) -> str:
    """Lowercase, no accents, underscores as spaces."""
    decomposed = unicodedata.normalize("NFKD", text.lower())
    no_accents = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return no_accents.replace("_", " ")


def _times(text: str) -> set[str]:
    return {f"{int(h):02d}:{m}" for h, m in _TIME_RE.findall(_norm(text))}


def _rooms(spec: dict[str, Any], text: str) -> set[str]:
    """Room ids mentioned in ``text``, matched on word boundaries (punctuation counts)."""
    normalized = _norm(text)
    return {
        room
        for room in spec["setting"]["rooms"]
        if re.search(rf"(?<![a-z0-9]){re.escape(_norm(room))}(?![a-z0-9])", normalized)
    }


def check_reply(
    spec: dict[str, Any], act: dict[str, Any], claim: Claim | None, text: str
) -> list[str]:
    """Issue codes for one reply. An empty list means the text may be said."""
    issues: list[str] = []
    words = len(text.split())
    if not text.strip():
        return ["EMPTY"]
    if words > int(act["max_words"]):
        issues.append("LENGTH")
    if any(term in _norm(text) for term in META_TERMS):
        issues.append("PERSONA_BREAK")

    rooms = _rooms(spec, text)
    times = _times(text)
    if claim is None:
        # deflect/omit: the line must not assert a place or a time.
        if rooms:
            issues.append("ROOM_MISMATCH")
        if times:
            issues.append("TIME_MISMATCH")
        return issues

    claim_time = claim.t or ""
    if claim.room is not None and _norm(claim.room) not in {_norm(r) for r in rooms}:
        issues.append("ROOM_MISSING")
    if rooms - {claim.room or ""}:
        issues.append("ROOM_MISMATCH")
    if claim.t is not None and claim_time not in times:
        issues.append("TIME_MISSING")
    if times - {claim_time}:
        issues.append("TIME_MISMATCH")
    return issues


def fallback_text(act: dict[str, Any], claim: Claim | None) -> str:
    """A fixed template line, used only after every generation attempt failed."""
    if claim is None or claim.room is None or claim.t is None:
        return "Não sei dizer com certeza."
    return f"Eu estava em {claim.room.replace('_', ' ')}, às {claim.t}."


@dataclass
class TurnDiagnostics:
    turn_index: int
    who: str
    act: str
    attempts: int
    first_issues: list[str]
    final_issues: list[str]
    fallback_used: bool
    fiscal: str
    words: int
    boca_ms_total: float
    boca_ms_first: float
    raw_outputs: list[str] = field(default_factory=list)


@dataclass
class CaseRun:
    case_id: str
    turns: list[dict[str, Any]]
    diagnostics: list[TurnDiagnostics]


def play_case(
    spec: dict[str, Any], questions: list[Question], generator: Generator | None
) -> CaseRun:
    """Run the interrogation. ``generator=None`` is the template-only control (no model)."""
    fiscal = Fiscal(spec)
    case_id = f"case{int(spec['seed']):05d}"
    turns: list[dict[str, Any]] = []
    diags: list[TurnDiagnostics] = []
    for index, question in enumerate(questions):
        turn_start = time.perf_counter()
        decision = choose_act(spec, question)
        verdict = fiscal.check_act(decision.act, decision.claim)
        if verdict.decision != ACCEPT:
            raise AssertionError(f"rules chose a line the fiscal rejects: {verdict.reason}")
        turn, diag = _play_turn(spec, fiscal, generator, decision, question, index, case_id)
        diag.words = len(turn["reply_text"].split())
        turn["latency_ms"]["turn"] = (time.perf_counter() - turn_start) * 1000.0
        turns.append(turn)
        diags.append(diag)
    return CaseRun(case_id=case_id, turns=turns, diagnostics=diags)


def _play_turn(
    spec: dict[str, Any],
    fiscal: Fiscal,
    generator: Generator | None,
    decision: Decision,
    question: Question,
    index: int,
    case_id: str,
) -> tuple[dict[str, Any], TurnDiagnostics]:
    act, claim = decision.act, decision.claim
    character = next(c for c in spec["characters"] if c["id"] == question.who)
    messages = build_messages(sheet_for(character), act, question, MAX_WORDS)

    raw: list[str] = []
    first_issues: list[str] = []
    final_issues: list[str] = []
    boca_total = 0.0
    boca_first = 0.0
    text = ""
    fallback = False
    attempts = 0
    if generator is None:
        text = fallback_text(act, claim)
        final_issues = check_reply(spec, act, claim, text)
    else:
        for attempt in range(MAX_ATTEMPTS):
            attempts += 1
            text, ms = timed_generate(generator, messages)
            boca_total += ms
            if attempt == 0:
                boca_first = ms
            raw.append(text)
            issues = check_reply(spec, act, claim, text)
            if attempt == 0:
                first_issues = issues
            if not issues:
                break
        else:
            fallback = True
            text = fallback_text(act, claim)
        final_issues = check_reply(spec, act, claim, text)

    record = {
        "schema_version": "0.1",
        "turn_id": f"{case_id}-t{index:02d}",
        "player_text": question.text(),
        "dialog_act": act,
        "reply_text": text,
        "latency_ms": {"boca": boca_total, "boca_first": boca_first},
    }
    errors = validate("TurnRecord", record) + validate("DialogAct", act)
    if errors:
        raise AssertionError(f"invalid contract: {errors}")
    diag = TurnDiagnostics(
        turn_index=index,
        who=question.who,
        act=str(act["act"]),
        attempts=attempts,
        first_issues=first_issues,
        final_issues=final_issues,
        fallback_used=fallback or generator is None,
        fiscal=ACCEPT,
        words=0,
        boca_ms_total=boca_total,
        boca_ms_first=boca_first,
        raw_outputs=raw,
    )
    return record, diag
