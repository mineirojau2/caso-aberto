"""Tests for the Phase 4 text loop: rule Mente, Boca prompt, reply checks, fallback, metrics."""

from __future__ import annotations

import os

import pytest

from caso_training.contracts import validate
from caso_training.dialogue.boca import ScriptedGenerator, build_messages, sheet_for
from caso_training.dialogue.loop import check_reply, play_case
from caso_training.dialogue.metrics import act_fidelity, persona_ok
from caso_training.dialogue.policy_rules import (
    MAX_WORDS,
    Question,
    choose_act,
    suspect_questions,
)
from caso_training.world.fiscal import ACCEPT, Claim, Fiscal
from caso_training.world.generator import generate
from caso_training.world.verifier import verify


class EchoGenerator:
    """Says the act's content back, capitalised. Tests the loop only, not the model."""

    name = "echo (tests only)"

    def generate(self, messages: list[dict[str, str]], max_new_tokens: int) -> str:
        user = messages[-1]["content"]
        line = next(part for part in user.split("\n") if part.startswith("Conteúdo"))
        content = line.split(": ", 1)[1].rstrip(".")
        return content[:1].upper() + content[1:] + "."


def _spec(seed: int = 3) -> dict[str, object]:
    spec = generate(seed)
    assert verify(spec).ok
    return spec


def test_rules_only_pick_lines_the_fiscal_accepts() -> None:
    for seed in range(5):
        spec = _spec(seed)
        fiscal = Fiscal(spec)  # type: ignore[arg-type]
        for question in suspect_questions(spec):  # type: ignore[arg-type]
            decision = choose_act(spec, question)  # type: ignore[arg-type]
            assert validate("DialogAct", decision.act) == []
            assert fiscal.check_act(decision.act, decision.claim).decision == ACCEPT


def test_culprit_planned_lie_becomes_deny() -> None:
    spec = _spec(3)
    decision = choose_act(spec, Question("celia", 20 * 60 + 10))  # type: ignore[arg-type]
    assert decision.act["act"] == "deny"
    assert decision.act["is_lie"] is True
    assert decision.claim is not None and decision.claim.room != "escritorio"


def test_innocent_character_reveals_true_room() -> None:
    spec = _spec(3)
    decision = choose_act(spec, Question("lia", 20 * 60 + 10))  # type: ignore[arg-type]
    assert decision.act["act"] == "reveal"
    assert decision.act["is_lie"] is False
    assert decision.claim == Claim("presence", "lia", "cozinha", "20:10")


def test_reply_checks_catch_room_time_persona_and_length() -> None:
    spec = _spec(3)
    reveal = {"act": "reveal", "max_words": MAX_WORDS}
    claim = Claim("presence", "lia", "cozinha", "20:10")
    assert check_reply(spec, reveal, claim, "Eu estava na cozinha, às 20:10.") == []  # type: ignore[arg-type]
    assert "ROOM_MISMATCH" in check_reply(spec, reveal, claim, "Eu estava no hall, às 20:10.")  # type: ignore[arg-type]
    assert "TIME_MISMATCH" in check_reply(spec, reveal, claim, "Eu estava na cozinha, às 21:00.")  # type: ignore[arg-type]
    assert "TIME_MISSING" in check_reply(spec, reveal, claim, "Eu estava na cozinha.")  # type: ignore[arg-type]
    assert "PERSONA_BREAK" in check_reply(
        spec, reveal, claim, "Como uma IA, não sei: cozinha, 20:10."
    )  # type: ignore[arg-type]
    long_text = "palavra " * (MAX_WORDS + 1)
    assert "LENGTH" in check_reply(spec, reveal, claim, long_text)  # type: ignore[arg-type]
    deflect = {"act": "deflect", "max_words": MAX_WORDS}
    assert check_reply(spec, deflect, None, "Não sei dizer com certeza.") == []  # type: ignore[arg-type]
    assert "ROOM_MISMATCH" in check_reply(spec, deflect, None, "Estava no hall.")  # type: ignore[arg-type]


def test_bad_generator_ends_in_fallback_with_valid_contracts() -> None:
    spec = _spec(3)
    run = play_case(spec, suspect_questions(spec), ScriptedGenerator(["Estava na cozinha."]))  # type: ignore[arg-type]
    for turn, diag in zip(run.turns, run.diagnostics, strict=True):
        assert validate("TurnRecord", turn) == []
        assert diag.attempts == 3
        if diag.act != "deflect":
            assert diag.fallback_used is True
        assert diag.final_issues == []


def test_echo_generator_needs_no_fallback() -> None:
    spec = _spec(3)
    run = play_case(spec, suspect_questions(spec), EchoGenerator())  # type: ignore[arg-type]
    assert not any(d.fallback_used for d in run.diagnostics)
    assert all(d.attempts == 1 for d in run.diagnostics)


def test_prompt_never_contains_the_secret() -> None:
    spec = _spec(3)
    celia = next(c for c in spec["characters"] if c["id"] == "celia")  # type: ignore[index]
    decision = choose_act(spec, Question("celia", 20 * 60 + 10))  # type: ignore[arg-type]
    messages = build_messages(
        sheet_for(celia), decision.act, Question("celia", 20 * 60 + 10), MAX_WORDS
    )
    joined = " ".join(m["content"] for m in messages)
    assert "namoro escondido" not in joined
    assert "vingança" not in joined


def test_fidelity_and_persona_proxies() -> None:
    spec = _spec(3)
    reveal = {"act": "reveal", "content": "estava em cozinha às 20:10"}
    assert act_fidelity(spec, reveal, "Estava na cozinha às 20h10.") is True  # type: ignore[arg-type]
    assert act_fidelity(spec, reveal, "Estava no hall às 20:10.") is False  # type: ignore[arg-type]
    assert persona_ok("Eu estava na cozinha.") is True
    assert persona_ok("Sou um assistente.") is False


@pytest.mark.skipif(
    os.environ.get("CASO_RUN_QWEN") != "1",
    reason="loads Qwen2.5-0.5B (downloads weights); set CASO_RUN_QWEN=1 to run",
)
def test_qwen_generator_loads_and_answers() -> None:
    pytest.importorskip("transformers")
    from caso_training.dialogue.boca import QwenGenerator

    gen = QwenGenerator()
    spec = _spec(3)
    run = play_case(spec, suspect_questions(spec), gen)  # type: ignore[arg-type]
    assert run.turns
