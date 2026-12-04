"""Tests for the free-dialogue screen (distillation, first step). Standard library and repo code only."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from caso_training.distill_screen.screen import (
    DUPLICATE_LINE,
    dedup_key,
    load_records,
    main,
    parse_record,
    run_screen,
)

ROOMS = ["cozinha", "sala", "jardim"]


def _row(**overrides: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "schema_version": "0.1",
        "case_id": "case00042",
        "speaker": "ary",
        "question": "Onde você estava às 20:10?",
        "answer": "Eu estava na cozinha, às 20:10.",
        "max_words": 30,
        "rooms": ROOMS,
        "claim": {"room": "cozinha", "t": "20:10"},
        "teacher": "Qwen2.5-7B-Instruct-GGUF Q6_K @bb5d59e",
    }
    row.update(overrides)
    return row


def _screen_rows(rows: list[dict[str, Any]], tmp_path: Path) -> tuple[dict[str, Any], list[str]]:
    src = tmp_path / "in.jsonl"
    src.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8"
    )
    manifest = run_screen(src, tmp_path / "out")
    rejected = (tmp_path / "out" / "SYNTHETIC_free_rejected.jsonl").read_text(encoding="utf-8")
    return manifest, rejected.splitlines()


def test_correct_room_and_time_is_accepted(tmp_path: Path) -> None:
    manifest, rejected = _screen_rows([_row()], tmp_path)
    assert manifest["accepted"] == 1
    assert rejected == []


@pytest.mark.parametrize(
    ("answer", "claim", "code"),
    [
        ("Eu estava na sala, às 20:10.", {"room": "cozinha", "t": "20:10"}, "ROOM_MISSING"),
        (
            "Eu estava na cozinha e na sala, às 20:10.",
            {"room": "cozinha", "t": "20:10"},
            "ROOM_MISMATCH",
        ),
        ("Eu estava na cozinha.", {"room": "cozinha", "t": "20:10"}, "TIME_MISSING"),
        ("Eu estava na cozinha, às 21:00.", {"room": "cozinha", "t": "20:10"}, "TIME_MISMATCH"),
        (
            "Como uma IA, eu estava na cozinha, às 20:10.",
            {"room": "cozinha", "t": "20:10"},
            "PERSONA_BREAK",
        ),
    ],
)
def test_factual_and_persona_problems_are_rejected(
    tmp_path: Path, answer: str, claim: dict[str, str], code: str
) -> None:
    manifest, rejected = _screen_rows([_row(answer=answer, claim=claim)], tmp_path)
    assert manifest["accepted"] == 0
    assert code in json.loads(rejected[0])["issues"]


def test_length_over_max_words_is_rejected(tmp_path: Path) -> None:
    long_answer = "Eu estava na cozinha, às 20:10 " + "muito " * 40
    manifest, rejected = _screen_rows([_row(answer=long_answer, max_words=10)], tmp_path)
    assert manifest["rejections_by_issue"] == {"LENGTH": 1}
    assert "LENGTH" in json.loads(rejected[0])["issues"]


def test_deflect_must_not_name_room_or_time(tmp_path: Path) -> None:
    rows = [
        _row(answer="Não lembro bem, foi uma noite longa.", claim=None),
        _row(answer="Não sei dizer, estava na sala às 20:10.", claim=None),
    ]
    manifest, rejected = _screen_rows(rows, tmp_path)
    assert manifest["accepted"] == 1
    assert "ROOM_MISMATCH" in json.loads(rejected[0])["issues"]
    assert "TIME_MISMATCH" in json.loads(rejected[0])["issues"]


def test_exact_repeat_is_rejected_ignoring_case_accents_and_punctuation(tmp_path: Path) -> None:
    rows = [
        _row(answer="Eu estava na cozinha, às 20:10."),
        _row(answer="EU ESTAVA NA COZINHA, ÀS 20:10!!"),
        _row(answer="Eu estava na cozinha, às 20:10.", case_id="case00043"),
    ]
    manifest, rejected = _screen_rows(rows, tmp_path)
    assert manifest["accepted"] == 1
    assert manifest["rejections_by_issue"] == {DUPLICATE_LINE: 2}


def test_rejected_line_does_not_block_a_later_identical_accepted_line(tmp_path: Path) -> None:
    rows = [
        _row(answer="Eu estava na sala, às 20:10."),  # rejected: ROOM_MISSING
        _row(answer="Eu estava na sala, às 20:10."),  # still rejected, not a duplicate
        _row(answer="Eu estava na cozinha, às 20:10."),
    ]
    manifest, _ = _screen_rows(rows, tmp_path)
    assert manifest["accepted"] == 1
    # A sala line against a cozinha claim is both missing the claimed room and naming another.
    assert manifest["rejections_by_issue"] == {"ROOM_MISSING": 2, "ROOM_MISMATCH": 2}


def test_accepted_lines_are_written_unchanged(tmp_path: Path) -> None:
    row = _row()
    manifest, _ = _screen_rows([row], tmp_path)
    accepted = (tmp_path / "out" / "SYNTHETIC_free_accepted.jsonl").read_text(encoding="utf-8")
    assert json.loads(accepted) == row
    assert manifest["teachers"] == [row["teacher"]]
    assert manifest["input"]["records"] == 1
    assert len(manifest["input"]["sha256"]) == 64


def test_marker_is_in_every_output_name(tmp_path: Path) -> None:
    src = tmp_path / "in.jsonl"
    src.write_text(json.dumps(_row()) + "\n", encoding="utf-8")
    run_screen(src, tmp_path / "out", marker="SAMPLE")
    names = sorted(p.name for p in (tmp_path / "out").iterdir())
    assert names == [
        "SAMPLE_free_accepted.jsonl",
        "SAMPLE_free_rejected.jsonl",
        "SAMPLE_free_screen.manifest.json",
    ]


def test_unknown_marker_is_refused(tmp_path: Path) -> None:
    src = tmp_path / "in.jsonl"
    src.write_text(json.dumps(_row()) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="marker"):
        run_screen(src, tmp_path / "out", marker="FULL")


def test_existing_outputs_are_not_overwritten_without_flag(tmp_path: Path) -> None:
    src = tmp_path / "in.jsonl"
    src.write_text(json.dumps(_row()) + "\n", encoding="utf-8")
    run_screen(src, tmp_path / "out")
    with pytest.raises(FileExistsError):
        run_screen(src, tmp_path / "out")
    run_screen(src, tmp_path / "out", overwrite=True)


def test_invalid_line_stops_with_line_number(tmp_path: Path) -> None:
    src = tmp_path / "in.jsonl"
    src.write_text(json.dumps(_row()) + "\n{not json\n", encoding="utf-8")
    with pytest.raises(ValueError, match="line 2"):
        load_records(src)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"schema_version": "0.2"}, "schema_version"),
        ({"max_words": 0}, "max_words"),
        ({"max_words": True}, "max_words"),
        ({"rooms": []}, "rooms"),
        ({"claim": {"room": "cozinha"}}, "claim"),
        ({"teacher": " "}, "teacher"),
    ],
)
def test_bad_fields_are_refused(change: dict[str, Any], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        parse_record(_row(**change), line_no=1)


def test_missing_key_is_refused() -> None:
    row = _row()
    del row["teacher"]
    with pytest.raises(ValueError, match="teacher"):
        parse_record(row, line_no=3)


def test_dedup_key_ignores_case_accents_and_punctuation() -> None:
    assert dedup_key("Não, eu NÃO sei!") == dedup_key("nao eu nao sei")


def test_cli_returns_zero_and_reports(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    src = tmp_path / "in.jsonl"
    src.write_text(json.dumps(_row()) + "\n", encoding="utf-8")
    assert main([str(src), "--out-dir", str(tmp_path / "out")]) == 0
    assert "1 accepted, 0 rejected" in capsys.readouterr().out


def test_cli_returns_one_on_bad_input(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    src = tmp_path / "in.jsonl"
    src.write_text("{}\n", encoding="utf-8")
    assert main([str(src), "--out-dir", str(tmp_path / "out")]) == 1
    assert "error:" in capsys.readouterr().err
