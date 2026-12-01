"""Tests of the pt-BR question script for the STT test set (Phase 2)."""

from __future__ import annotations

import json
from pathlib import Path

from caso_training.stt.script import (
    NAME_DISPLAY,
    SCRIPT_SIZE,
    TEMPLATES,
    build_script,
    is_pt_br_text,
    to_document,
)
from caso_training.world.config import NAMES, ROOMS

COMMITTED = (
    Path(__file__).resolve().parents[2]
    / "tools"
    / "recorder"
    / "prompts"
    / "perguntas_pt_br_v1.json"
)


def test_size_and_unique_texts() -> None:
    items = build_script()
    assert len(items) == SCRIPT_SIZE == 300
    assert len({item["text"] for item in items}) == 300


def test_ids_are_sequential() -> None:
    ids = [item["id"] for item in build_script()]
    assert ids == [f"Q{n:03d}" for n in range(1, 301)]


def test_build_is_deterministic() -> None:
    assert build_script() == build_script()


def test_all_slots_filled_and_sentences_look_like_questions() -> None:
    for item in build_script():
        text = item["text"]
        assert "{" not in text and "}" not in text, text
        assert text[0].isupper(), text
        assert text.rstrip().endswith(("?", ".")), text
        assert 3 <= item["words"] <= 25, text


def test_only_portuguese_characters() -> None:
    for item in build_script():
        assert is_pt_br_text(item["text"]), item["text"]


def test_names_and_rooms_come_from_the_generator() -> None:
    assert set(NAME_DISPLAY) == set(NAMES)
    for room in ROOMS:
        assert "_" not in room.replace("_", " ")
    used = {slot for item in build_script() for slot in item["slots"].values()}
    assert any(name in used for name in NAME_DISPLAY.values())


def test_templates_are_distinct_and_all_used_somewhere() -> None:
    assert len(set(TEMPLATES)) == len(TEMPLATES)
    used = {item["template"] for item in build_script()}
    assert len(used) >= len(TEMPLATES) * 0.9


def test_committed_file_matches_generator() -> None:
    document = json.loads(COMMITTED.read_text(encoding="utf-8"))
    assert document == to_document(build_script())
