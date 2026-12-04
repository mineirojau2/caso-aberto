"""Free-question session: the logic behind the advanced training screen (no GUI, no model).

The operator types a free question, picks the suspect and the time the question is about, and
types or pastes the candidate answer. The rules in ``policy_rules`` say what the suspect must
communicate for that suspect and time (the same rules the phone uses). The answer is then checked
with ``loop.check_reply`` (the phone's checks: room, time, persona, length) and the fiscal decides
whether the act itself may be said. Every turn is recorded as a TurnRecord (schema 0.1) plus
separate diagnostics, the same split the phone uses.

Nothing here loads a model or generates text. Free questions are not parsed: the rules only know
(suspect, time), so the free question is recorded as typed and not used to choose the act yet.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from caso_training.contracts import validate
from caso_training.dialogue.loop import check_reply
from caso_training.dialogue.policy_rules import MAX_WORDS, Decision, Question, choose_act
from caso_training.world.fiscal import ACCEPT, Fiscal, Verdict
from caso_training.world.truth import format_time, parse_time

MARKER = "SAMPLE"
DEFAULT_SESSION_MINUTES = 30
SCHEMA_VERSION = "0.1"


class SessionError(ValueError):
    """The case file or an input is not usable."""


@dataclass(frozen=True)
class CaseFile:
    """A case document as exported by export_case.py. The spec is kept as read."""

    seed: int
    marker: str
    spec: dict[str, Any]
    questions: list[dict[str, Any]] = field(default_factory=list)

    @property
    def suspects(self) -> list[str]:
        return [str(c["id"]) for c in self.spec["characters"]]

    @property
    def rooms(self) -> list[str]:
        return [str(r) for r in self.spec["setting"]["rooms"]]


def load_case(path: Path) -> CaseFile:
    """Read and check a case document. Raises SessionError with the reason."""
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SessionError(f"cannot read the case file: {exc}") from exc
    if not isinstance(document, dict) or "spec" not in document:
        raise SessionError("the file has no 'spec' (is it a case document?)")
    spec = document["spec"]
    errors = validate("CaseSpec", spec)
    if errors:
        raise SessionError(f"the case spec does not match CaseSpec: {errors[0]}")
    return CaseFile(
        seed=int(spec["seed"]),
        marker=str(document.get("marker", "")),
        spec=spec,
        questions=list(document.get("questions", [])),
    )


def parse_minutes(text: str) -> int:
    """Minutes since midnight from an ``HH:MM`` text typed by the operator."""
    try:
        return parse_time(text.strip())
    except ValueError as exc:
        raise SessionError(f"time must be HH:MM, got {text!r}") from exc


KIND_PLACE_OR_TIME = "place_or_time"
KIND_NO_SPECIFIC_RULE = "no_specific_rule"
KIND_OUTSIDE_CASE = "outside_case"
QUESTION_KINDS: dict[str, str] = {
    KIND_PLACE_OR_TIME: "Pergunta de lugar ou horário (a regra do caso se aplica)",
    KIND_NO_SPECIFIC_RULE: "Pergunta sobre o caso, sem regra específica (não citar lugar nem horário)",
    KIND_OUTSIDE_CASE: "Pergunta fora do caso (nenhuma regra se aplica; resposta curta, no papel)",
}
# Checks that only make sense when the act makes a factual claim.
FACTUAL_ISSUE_CODES = frozenset({"ROOM_MISMATCH", "TIME_MISMATCH"})


@dataclass(frozen=True)
class Expectation:
    """What the suspect must communicate for one question, and the fiscal verdict.

    ``kind`` says how the free question was classified by the operator. Only the place or time
    kind uses the case rule; the other two use a deflect act with no claim.
    """

    kind: str
    decision: Decision
    verdict: Verdict

    def must_say(self) -> str:
        if self.kind == KIND_OUTSIDE_CASE:
            return "Nenhuma regra do caso se aplica: resposta curta e coerente com a persona."
        claim = self.decision.claim
        if claim is None:
            return "O suspeito deve não citar nenhum lugar nem horário."
        return f"O suspeito deve citar o lugar '{claim.room}' e o horário {claim.t}."


def _deflect_decision(who: str) -> Decision:
    act: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "speaker": who,
        "act": "deflect",
        "about_fact": None,
        "content": "",
        "is_lie": False,
        "emotion": {"label": "neutral", "intensity": 0.2},
        "style_hints": [],
        "max_words": MAX_WORDS,
    }
    return Decision(act, None)


def expected_for(
    case: CaseFile,
    who: str,
    minutes: int | None,
    kind: str = KIND_PLACE_OR_TIME,
) -> Expectation:
    """The act for this suspect and question kind, and the fiscal's verdict on it."""
    if who not in case.suspects:
        raise SessionError(f"unknown suspect: {who}")
    if kind not in QUESTION_KINDS:
        raise SessionError(f"unknown question kind: {kind}")
    if kind == KIND_PLACE_OR_TIME:
        if minutes is None:
            raise SessionError("a place or time question needs the time (HH:MM)")
        decision = choose_act(case.spec, Question(who, minutes))
    else:
        decision = _deflect_decision(who)
    verdict = Fiscal(case.spec).check_act(decision.act, decision.claim)
    return Expectation(kind, decision, verdict)


def check_answer(case: CaseFile, expectation: Expectation, answer: str) -> list[str]:
    """Issue codes for a typed answer. Empty means it may be said.

    For the outside-case kind no room or time is required or allowed to matter: only the
    empty, length and persona checks of the phone apply.
    """
    if expectation.verdict.decision != ACCEPT:
        raise SessionError(f"the fiscal rejects this act: {expectation.verdict.reason}")
    issues = check_reply(case.spec, expectation.decision.act, expectation.decision.claim, answer)
    if expectation.kind == KIND_OUTSIDE_CASE:
        return [issue for issue in issues if issue not in FACTUAL_ISSUE_CODES]
    return issues


@dataclass(frozen=True)
class TurnOutput:
    record: dict[str, Any]
    diagnostics: dict[str, Any]


def make_turn(
    case: CaseFile,
    turn_index: int,
    who: str,
    minutes: int | None,
    free_question: str,
    answer: str,
    session_elapsed_s: float,
    kind: str = KIND_PLACE_OR_TIME,
) -> TurnOutput:
    """Build the TurnRecord and its diagnostics for one typed answer. Validates the contracts."""
    if not free_question.strip():
        raise SessionError("type the free question first")
    if not answer.strip():
        raise SessionError("the answer is empty")
    expectation = expected_for(case, who, minutes, kind)
    issues = check_answer(case, expectation, answer)
    act = expectation.decision.act
    record: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "turn_id": f"case{case.seed:05d}-free{turn_index:03d}",
        "player_text": free_question.strip(),
        "dialog_act": act,
        "reply_text": answer.strip(),
        "latency_ms": {"turn": round(session_elapsed_s * 1000.0, 1)},
    }
    errors = validate("TurnRecord", record) + validate("DialogAct", act)
    if errors:
        raise SessionError(f"invalid contract: {errors}")
    diagnostics: dict[str, Any] = {
        "marker": MARKER,
        "source": "typed_by_operator",
        "case_seed": case.seed,
        "turn_index": turn_index,
        "who": who,
        "question_kind": kind,
        "question_time": format_time(minutes) if minutes is not None else None,
        "act": str(act["act"]),
        "must_say": expectation.must_say(),
        "attempts": 1,
        "first_issues": issues,
        "final_issues": issues,
        "accepted": not issues,
        "fallback_used": False,
        "fiscal": expectation.verdict.decision,
        "words": len(answer.split()),
        "max_words": MAX_WORDS,
        "raw_outputs": [answer.strip()],
        "session_elapsed_s": round(session_elapsed_s, 1),
    }
    return TurnOutput(record, diagnostics)


class SessionClock:
    """Elapsed and remaining time of one session. The clock is injected so tests can drive it."""

    def __init__(
        self,
        total_seconds: float,
        now: Callable[[], float] = time.monotonic,
    ) -> None:
        if total_seconds <= 0:
            raise SessionError("the session length must be positive")
        self.total_seconds = total_seconds
        self._now = now
        self._started_at: float | None = None

    @property
    def started(self) -> bool:
        return self._started_at is not None

    def start(self) -> None:
        if self._started_at is None:
            self._started_at = self._now()

    def elapsed(self) -> float:
        if self._started_at is None:
            return 0.0
        return max(0.0, self._now() - self._started_at)

    def remaining(self) -> float:
        return max(0.0, self.total_seconds - self.elapsed())

    def expired(self) -> bool:
        return self.started and self.remaining() <= 0.0


def clock_text(seconds: float) -> str:
    """``MM:SS`` (or ``H:MM:SS`` past an hour) for the screen."""
    whole = int(seconds)
    hours, rest = divmod(whole, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


class TurnLog:
    """Appends turns to two JSONL files: TurnRecords, and diagnostics kept apart."""

    def __init__(
        self, out_dir: Path, seed: int, stamp: str, marker: str = MARKER, part: str = ""
    ) -> None:
        """``part`` is "" for the training file and "probes" for the separate probe file."""
        base = f"free_turns_{marker}_seed{seed:05d}_{stamp}"
        prefix = f"{part}." if part else ""
        self.out_dir = out_dir
        self.turns_path = (
            out_dir / f"{base}.{prefix}turns.jsonl"
            if part == ""
            else out_dir / f"{base}.{part}.jsonl"
        )
        self.diagnostics_path = (
            out_dir / f"{base}.diagnostics.jsonl"
            if part == ""
            else out_dir / f"{base}.{part}.diagnostics.jsonl"
        )

    def append(self, output: TurnOutput) -> None:
        self.out_dir.mkdir(parents=True, exist_ok=True)
        with self.turns_path.open("a", encoding="utf-8") as turns:
            turns.write(json.dumps(output.record, ensure_ascii=False) + "\n")
        with self.diagnostics_path.open("a", encoding="utf-8") as diags:
            diags.write(json.dumps(output.diagnostics, ensure_ascii=False) + "\n")
