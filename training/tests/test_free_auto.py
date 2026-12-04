"""Tests for the automatic training run: question bank, candidate checks, pacing, files, generated cases."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from caso_training.contracts import validate
from caso_training.dialogue.policy_rules import MAX_WORDS
from caso_training.free_dialogue.auto import (
    DEFAULT_TURNS_PER_MINUTE,
    AutoRun,
    build_question_bank,
    suspect_times,
)
from caso_training.free_dialogue.generated import describe_case, generate_case, write_case
from caso_training.free_dialogue.session import (
    KIND_NO_SPECIFIC_RULE,
    KIND_OUTSIDE_CASE,
    KIND_PLACE_OR_TIME,
    load_case,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SAMPLE_CASE = (
    REPO_ROOT / "engine" / "sample" / "src" / "main" / "assets" / "dialogue" / "case_seed3.json"
)
TIME_RE = re.compile(r"\d{1,2}:\d{2}")
KNOWN_CODES = {
    "LENGTH",
    "PERSONA_BREAK",
    "ROOM_MISMATCH",
    "ROOM_MISSING",
    "TIME_MISMATCH",
    "TIME_MISSING",
}


@pytest.fixture
def case():
    return load_case(SAMPLE_CASE)


def test_bank_has_all_three_kinds_for_every_suspect(case):
    bank = build_question_bank(case)
    for who in case.suspects:
        kinds = {q.kind for q in bank if q.who == who}
        assert kinds == {KIND_PLACE_OR_TIME, KIND_NO_SPECIFIC_RULE, KIND_OUTSIDE_CASE}


def test_only_place_or_time_uses_case_facts(case):
    bank = build_question_bank(case)
    for question in bank:
        if question.kind == KIND_PLACE_OR_TIME:
            assert question.minutes in suspect_times(case.spec, question.who)
            assert TIME_RE.search(question.text)
        else:
            assert question.minutes is None
            assert not TIME_RE.search(question.text)
            for room in case.rooms:
                assert room not in question.text


def test_bank_order_is_reproducible(case):
    assert build_question_bank(case) == build_question_bank(case)


def test_correct_templates_pass_the_checks(case, tmp_path):
    run = AutoRun(case, tmp_path, "t1", probe_every=0)
    run.run_chunk(elapsed_s=3600.0, chunk=len(run.bank), stop_at=len(run.bank))
    assert run.turn_index == len(run.bank)
    assert run.rejected == 0
    assert run.probes == 0


def test_probes_fail_the_checks_and_are_labelled(case, tmp_path):
    run = AutoRun(case, tmp_path, "t2", probe_every=4)
    run.run_chunk(elapsed_s=3600.0, chunk=len(run.bank), stop_at=len(run.bank))
    assert run.rejected > 0
    assert run.probes == run.turn_index // 4
    assert set(run.issue_counts) <= KNOWN_CODES
    lines = [
        json.loads(x) for x in run.log.diagnostics_path.read_text(encoding="utf-8").splitlines()
    ]
    probes = [d for d in lines if d["probe"]]
    assert probes and all(d["answer_source"].startswith("template_probe:") for d in probes)
    assert all(d["marker"] == "SAMPLE" for d in lines)


def test_files_are_marked_and_valid(case, tmp_path):
    run = AutoRun(case, tmp_path, "t3", probe_every=4)
    run.run_chunk(elapsed_s=3600.0, chunk=20, stop_at=20)
    assert "SAMPLE" in run.log.turns_path.name
    assert "auto-t3" in run.log.turns_path.name
    turns = [json.loads(x) for x in run.log.turns_path.read_text(encoding="utf-8").splitlines()]
    assert len(turns) == 20
    for record in turns:
        assert validate("TurnRecord", record) == []


def test_pacing_limits_questions_per_minute(case, tmp_path):
    run = AutoRun(case, tmp_path, "t4", turns_per_minute=DEFAULT_TURNS_PER_MINUTE)
    assert run.budget(0.0) == 0
    assert run.budget(1.0, chunk=10_000) == int(DEFAULT_TURNS_PER_MINUTE / 60.0)
    run.run_chunk(elapsed_s=60.0, chunk=10_000)
    assert run.turn_index == int(DEFAULT_TURNS_PER_MINUTE)


def test_drain_lines_keeps_one_line_per_turn(case, tmp_path):
    run = AutoRun(case, tmp_path, "t5", probe_every=0)
    run.run_chunk(elapsed_s=3600.0, chunk=5, stop_at=5)
    lines = run.drain_lines()
    assert len(lines) == 5
    assert run.drain_lines() == []


def test_generated_case_is_verified_and_round_trips(tmp_path):
    generated = generate_case(1)
    path = write_case(generated, tmp_path)
    assert "SYNTHETIC" in path.name
    loaded = load_case(path)
    assert loaded.marker == "SYNTHETIC"
    assert loaded.seed == generated.seed
    text = describe_case(loaded.spec)
    assert loaded.spec["culprit"] in text
    for room in loaded.rooms:
        assert room.replace("_", " ") in text


def test_training_runs_on_generated_case(tmp_path):
    generated = generate_case(1)
    run = AutoRun(generated.case, tmp_path, "gen", probe_every=4)
    run.run_chunk(elapsed_s=3600.0, chunk=30, stop_at=30)
    assert run.turn_index == 30
    assert run.skipped == 0


def _room_names(spec):
    return {str(r) for r in spec["setting"]["rooms"]}


def test_non_place_answers_never_name_a_room_or_time(case, tmp_path):
    run = AutoRun(case, tmp_path, "t6", probe_every=4)
    run.run_chunk(elapsed_s=3600.0, chunk=len(run.bank), stop_at=len(run.bank))
    lines = [
        json.loads(x) for x in run.log.diagnostics_path.read_text(encoding="utf-8").splitlines()
    ]
    rooms = {r.replace("_", " ") for r in _room_names(case.spec)} | _room_names(case.spec)
    checked = 0
    for diag in lines:
        if diag["question_kind"] == KIND_PLACE_OR_TIME:
            continue
        checked += 1
        answer = json.loads(
            run.log.turns_path.read_text(encoding="utf-8").splitlines()[diag["turn_index"]]
        )["reply_text"]
        assert not TIME_RE.search(answer), answer
        assert not any(room in answer.lower() for room in rooms), answer
    assert checked > 0


def test_question_wording_is_varied_and_anchored(case):
    bank = build_question_bank(case)
    texts = {q.text for q in bank if q.kind == KIND_NO_SPECIFIC_RULE}
    assert len(texts) >= 20
    assert any(case.spec["setting"]["place"] in t for t in texts)


def test_lore_is_text_and_matches_the_timeline():
    generated = generate_case(1)
    spec = generated.document["spec"]
    before = json.dumps(spec, sort_keys=True)
    lore = generated.document["lore"]
    assert json.dumps(spec, sort_keys=True) == before
    assert any(spec["setting"]["place"] in line for line in lore["history"])
    assert len(lore["suspects"]) == len(spec["characters"])
    for line in lore["meetings"]:
        assert "linha do tempo registra" in line
    assert lore["crime"].startswith("O furto aparece na linha do tempo")
    assert describe_case(spec, lore).count("História:") == 1


def test_long_questions_are_recorded_even_when_the_answer_fails(case, tmp_path):
    bank = build_question_bank(case)
    longest = max(len(q.text.split()) for q in bank)
    assert longest > MAX_WORDS
    run = AutoRun(case, tmp_path, "t7", probe_every=2)
    run.run_chunk(elapsed_s=3600.0, chunk=len(bank), stop_at=len(bank))
    assert run.skipped == 0
    assert run.turn_index == len(bank)
    turns = [json.loads(x) for x in run.log.turns_path.read_text(encoding="utf-8").splitlines()]
    recorded_long = [t for t in turns if len(t["player_text"].split()) > MAX_WORDS]
    assert recorded_long
    assert run.rejected > 0
