"""Tests for the free-question session: case reading, rule expectation, checks, clock and logs."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from caso_training.contracts import validate
from caso_training.dialogue.loop import fallback_text
from caso_training.dialogue.policy_rules import Question, choose_act
from caso_training.free_dialogue.session import (
    SessionClock,
    SessionError,
    TurnLog,
    check_answer,
    clock_text,
    expected_for,
    load_case,
    make_turn,
    parse_minutes,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SAMPLE_CASE = (
    REPO_ROOT / "engine" / "sample" / "src" / "main" / "assets" / "dialogue" / "case_seed3.json"
)


@pytest.fixture
def case():
    return load_case(SAMPLE_CASE)


def _claim_suspect(case) -> tuple[str, int, str]:
    """A (suspect, minutes, correct answer) where the rules make a claim."""
    for question in case.questions:
        expectation = expected_for(case, question["who"], question["minutes"])
        if expectation.decision.claim is not None:
            return (
                question["who"],
                question["minutes"],
                fallback_text(expectation.decision.act, expectation.decision.claim),
            )
    raise AssertionError("the sample case has no question with a claim")


def _deflect_suspect(case) -> tuple[str, int]:
    for who in case.suspects:
        for minutes in range(0, 24 * 60, 5):
            if expected_for(case, who, minutes).decision.claim is None:
                return who, minutes
    raise AssertionError("no deflect question found")


def test_sample_case_is_read_and_matches_contract(case):
    assert case.seed == 3
    # The marker comes from the asset file; the screen adds its own SAMPLE tag to file names.
    assert case.marker == json.loads(SAMPLE_CASE.read_text(encoding="utf-8"))["marker"]
    assert case.suspects
    assert validate("CaseSpec", case.spec) == []


def test_expected_act_is_the_phone_rule(case):
    for question in case.questions:
        expectation = expected_for(case, question["who"], question["minutes"])
        rule = choose_act(case.spec, Question(question["who"], question["minutes"]))
        assert expectation.decision.act == rule.act
        assert expectation.verdict.accepted


def test_correct_answer_passes_the_checks(case):
    who, minutes, answer = _claim_suspect(case)
    turn = make_turn(case, 0, who, minutes, "Onde você estava?", answer, 12.5)
    assert turn.diagnostics["final_issues"] == []
    assert turn.diagnostics["accepted"] is True
    assert turn.record["reply_text"] == answer


def test_wrong_room_and_time_are_flagged(case):
    who, minutes, answer = _claim_suspect(case)
    expectation = expected_for(case, who, minutes)
    claim = expectation.decision.claim
    assert claim is not None
    other_room = next(r for r in case.rooms if r != claim.room)
    wrong_room = f"Eu estava em {other_room.replace('_', ' ')}, às {claim.t}."
    wrong_time = f"Eu estava em {claim.room.replace('_', ' ')}, às 23:59."
    assert "ROOM_MISMATCH" in check_answer(case, expectation, wrong_room)
    assert "TIME_MISMATCH" in check_answer(case, expectation, wrong_time)


def test_persona_break_and_length_are_flagged(case):
    who, minutes, answer = _claim_suspect(case)
    expectation = expected_for(case, who, minutes)
    assert "PERSONA_BREAK" in check_answer(case, expectation, "Como uma IA, " + answer)
    long_answer = " ".join(["palavra"] * 40) + " " + answer
    assert "LENGTH" in check_answer(case, expectation, long_answer)


def test_deflect_answer_must_not_name_a_room_or_time(case):
    who, minutes = _deflect_suspect(case)
    expectation = expected_for(case, who, minutes)
    assert check_answer(case, expectation, "Não me lembro bem disso.") == []
    assert "ROOM_MISMATCH" in check_answer(
        case, expectation, f"Estava no {case.rooms[0].replace('_', ' ')}."
    )


def test_empty_answer_and_bad_inputs_are_refused(case):
    who, minutes, _ = _claim_suspect(case)
    with pytest.raises(SessionError):
        make_turn(case, 0, who, minutes, "Onde você estava?", "   ", 1.0)
    with pytest.raises(SessionError):
        make_turn(case, 0, who, minutes, "  ", "Eu estava.", 1.0)
    with pytest.raises(SessionError):
        expected_for(case, "nao_existe", minutes)
    with pytest.raises(SessionError):
        parse_minutes("25:99")


def test_clock_counts_elapsed_and_remaining():
    now = [100.0]
    clock = SessionClock(60.0, now=lambda: now[0])
    assert clock.elapsed() == 0.0 and not clock.started
    now[0] = 130.0
    assert clock.elapsed() == 0.0  # not started yet
    clock.start()
    now[0] = 150.0
    assert clock.elapsed() == pytest.approx(20.0)
    assert clock.remaining() == pytest.approx(40.0)
    now[0] = 400.0
    assert clock.remaining() == 0.0
    assert clock.expired()
    assert clock_text(3725) == "1:02:05"
    assert clock_text(65) == "01:05"


def test_turn_log_writes_marked_files(case, tmp_path: Path):
    who, minutes, answer = _claim_suspect(case)
    log = TurnLog(tmp_path / "out", case.seed, "20261204-120000")
    log.append(make_turn(case, 0, who, minutes, "Onde você estava?", answer, 3.0))
    assert "SAMPLE" in log.turns_path.name
    assert "SAMPLE" in log.diagnostics_path.name
    turn_line = json.loads(log.turns_path.read_text(encoding="utf-8").splitlines()[0])
    diag_line = json.loads(log.diagnostics_path.read_text(encoding="utf-8").splitlines()[0])
    assert validate("TurnRecord", turn_line) == []
    assert "accepted" not in turn_line
    assert diag_line["accepted"] is True
    assert diag_line["source"] == "typed_by_operator"


def test_outside_case_question_has_no_rule_and_accepts_a_short_persona_reply(case):
    from caso_training.free_dialogue.session import KIND_OUTSIDE_CASE

    who = case.suspects[0]
    expectation = expected_for(case, who, None, KIND_OUTSIDE_CASE)
    assert expectation.decision.claim is None
    assert "Nenhuma regra" in expectation.must_say()
    # A short, in-character answer passes, even if it names a room or a time.
    assert check_answer(case, expectation, "Meu nome é esse mesmo, senhor.") == []
    assert check_answer(case, expectation, "Eu estava na cozinha, às 20:10.") == []
    assert "PERSONA_BREAK" in check_answer(case, expectation, "Como uma IA, eu não tenho nome.")
    assert "LENGTH" in check_answer(case, expectation, " ".join(["palavra"] * 40))


def test_no_specific_rule_question_must_not_name_room_or_time(case):
    from caso_training.free_dialogue.session import KIND_NO_SPECIFIC_RULE

    who = case.suspects[0]
    expectation = expected_for(case, who, None, KIND_NO_SPECIFIC_RULE)
    assert expectation.decision.claim is None
    assert check_answer(case, expectation, "Não sei dizer com certeza.") == []
    assert "ROOM_MISMATCH" in check_answer(
        case, expectation, f"Estava no {case.rooms[0].replace('_', ' ')}."
    )


def test_place_or_time_question_needs_a_time(case):
    with pytest.raises(SessionError):
        expected_for(case, case.suspects[0], None)


def test_turn_records_the_question_kind(case):
    from caso_training.free_dialogue.session import KIND_OUTSIDE_CASE

    turn = make_turn(
        case,
        0,
        case.suspects[0],
        None,
        "Qual o seu nome?",
        "Pode me chamar de Lia.",
        2.0,
        kind=KIND_OUTSIDE_CASE,
    )
    assert turn.diagnostics["question_kind"] == KIND_OUTSIDE_CASE
    assert turn.diagnostics["question_time"] is None
    assert turn.diagnostics["accepted"] is True
    assert validate("TurnRecord", turn.record) == []
