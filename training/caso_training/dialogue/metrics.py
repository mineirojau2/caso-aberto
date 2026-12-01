"""Automatic metrics for the Phase 4 text loop (CLAUDE.md section 8, Fase 4).

These are lexical proxies, computed without a model:
- act fidelity: the reply states the same rooms and times as the act's content
  (for reveal/deny), or states none (for deflect);
- persona: no meta term (the character never talks about being an AI or a model);
- contradictions: factual issues in the first raw Boca line, and in the final line;
- length: words within the act's max_words;
- latency: host wall-clock time of the Boca and of the whole turn.

The LLM judge (development only, validated by hand) is not part of this module and
has not been run. See docs/metrics.md.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from typing import Any

from caso_training.dialogue.loop import (
    FACTUAL_ISSUES,
    META_TERMS,
    CaseRun,
    _norm,
    _rooms,
    _times,
)


@dataclass(frozen=True)
class TurnRow:
    case_id: str
    turn_id: str
    act: str
    reply: str
    act_fidelity: bool
    persona_ok: bool
    contradiction_first: bool
    contradiction_final: bool
    length_ok: bool
    words: int
    attempts: int
    fallback_used: bool
    boca_ms: float
    turn_ms: float


def act_fidelity(spec: dict[str, Any], act: dict[str, Any], reply: str) -> bool:
    """Same rooms and times as the act's content, for reveal/deny; none for deflect/omit."""
    if act["act"] in ("reveal", "deny"):
        content = str(act["content"])
        return _rooms(spec, content) == _rooms(spec, reply) and _times(content) == _times(reply)
    return not _rooms(spec, reply) and not _times(reply)


def persona_ok(reply: str) -> bool:
    return not any(term in _norm(reply) for term in META_TERMS)


def build_rows(spec_by_case: dict[str, dict[str, Any]], runs: list[CaseRun]) -> list[TurnRow]:
    rows: list[TurnRow] = []
    for run in runs:
        spec = spec_by_case[run.case_id]
        for turn, diag in zip(run.turns, run.diagnostics, strict=True):
            reply = str(turn["reply_text"])
            act = turn["dialog_act"]
            rows.append(
                TurnRow(
                    case_id=run.case_id,
                    turn_id=str(turn["turn_id"]),
                    act=str(act["act"]),
                    reply=reply,
                    act_fidelity=act_fidelity(spec, act, reply),
                    persona_ok=persona_ok(reply),
                    contradiction_first=bool(FACTUAL_ISSUES & set(diag.first_issues)),
                    contradiction_final=bool(FACTUAL_ISSUES & set(diag.final_issues)),
                    length_ok=diag.words <= int(act["max_words"]),
                    words=diag.words,
                    attempts=diag.attempts,
                    fallback_used=diag.fallback_used,
                    boca_ms=float(turn["latency_ms"]["boca"]),
                    turn_ms=float(turn["latency_ms"]["turn"]),
                )
            )
    return rows


def _rate(flags: list[bool]) -> float:
    return sum(flags) / len(flags) if flags else float("nan")


def _p90(values: list[float]) -> float:
    if len(values) < 2:
        return values[0] if values else float("nan")
    return statistics.quantiles(values, n=10, method="inclusive")[8]


def aggregate(rows: list[TurnRow]) -> dict[str, Any]:
    """Summary over turns (not over repetitions: one run per backend)."""
    by_act: dict[str, list[bool]] = {}
    for row in rows:
        by_act.setdefault(row.act, []).append(row.act_fidelity)
    boca = [r.boca_ms for r in rows if r.boca_ms > 0]
    turn = [r.turn_ms for r in rows]
    return {
        "turns": len(rows),
        "cases": len({r.case_id for r in rows}),
        "act_fidelity": _rate([r.act_fidelity for r in rows]),
        "act_fidelity_by_act": {k: _rate(v) for k, v in sorted(by_act.items())},
        "persona_ok": _rate([r.persona_ok for r in rows]),
        "contradiction_first_attempt": _rate([r.contradiction_first for r in rows]),
        "contradiction_final": _rate([r.contradiction_final for r in rows]),
        "length_ok": _rate([r.length_ok for r in rows]),
        "words_mean": statistics.fmean([r.words for r in rows]) if rows else float("nan"),
        "fallback_rate": _rate([r.fallback_used for r in rows]),
        "attempts_mean": statistics.fmean([r.attempts for r in rows]) if rows else float("nan"),
        "boca_ms_median": statistics.median(boca) if boca else float("nan"),
        "boca_ms_p90": _p90(boca),
        "turn_ms_median": statistics.median(turn) if turn else float("nan"),
        "turn_ms_p90": _p90(turn),
    }
