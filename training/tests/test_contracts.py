"""Contract validation tests (CLAUDE.md section 6 and Annexes A and B)."""

from __future__ import annotations

import copy
from typing import Any

import pytest

from caso_training.contracts import contract_names, load_schema, validate

# Annex A, CaseSpec version 0 (written out in full so the test is self-contained).
CASE_SPEC_ANNEX_A: dict[str, Any] = {
    "schema_version": "0.1",
    "seed": 48213,
    "template": "theft",
    "setting": {
        "place": "Pensão Santa Clara",
        "era": "1958",
        "rooms": ["hall", "cozinha", "quarto_3", "jardim"],
    },
    "victim_or_target": {"type": "object", "name": "broche de esmeralda", "owner": "dona_lurdes"},
    "culprit": "seu_ary",
    "characters": [
        {"id": "seu_ary", "role": "hospede", "secret": "dívidas de jogo", "motive": "pagar agiota"},
        {"id": "celia", "role": "cozinheira", "secret": "namoro escondido", "motive": None},
        {"id": "lurdes", "role": "dona", "secret": None, "motive": None},
    ],
    "timeline": [
        {"t": "21:10", "who": "seu_ary", "where": "quarto_3", "action": "entra"},
        {"t": "21:25", "who": "celia", "where": "jardim", "action": "encontra namorado"},
    ],
    "facts": [
        {
            "id": "f1",
            "statement": "seu_ary estava no quarto_3 às 21:10",
            "known_by": ["seu_ary"],
            "discoverable_via": ["clue_lama_sapato"],
        }
    ],
    "planned_lies": [{"by": "celia", "about": "f_celia_jardim", "reason": "esconder namoro"}],
    "clues": [{"id": "clue_lama_sapato", "where": "quarto_3", "supports": ["f1"]}],
    "solution_path": ["clue_lama_sapato", "depoimento_celia_contradiz", "f1"],
}

# Annex B, DialogAct version 0.
DIALOG_ACT_ANNEX_B: dict[str, Any] = {
    "schema_version": "0.1",
    "speaker": "celia",
    "act": "deny",
    "about_fact": "f_celia_jardim",
    "content": "estava na cozinha lavando a louça",
    "is_lie": True,
    "emotion": {"label": "nervous", "intensity": 0.6},
    "style_hints": ["frases curtas", "muda de assunto"],
    "max_words": 30,
}

VALID_SAMPLES: dict[str, dict[str, Any]] = {
    "CaseSpec": CASE_SPEC_ANNEX_A,
    "DialogAct": DIALOG_ACT_ANNEX_B,
    "CharacterSheet": {
        "schema_version": "0.1",
        "id": "celia",
        "name": "Célia",
        "personality": ["reservada"],
        "speech_style": ["frases curtas"],
        "voice": {"voice_id": "pt-br-a"},
        "secrets": ["namoro escondido"],
        "tells": ["mexe nas mãos"],
    },
    "BeliefState": {
        "schema_version": "0.1",
        "known_facts": ["f1"],
        "suspicions": {"seu_ary": 0.7},
        "current_line": "horário",
    },
    "PolicyAction": {
        "schema_version": "0.1",
        "act": "deny",
        "emotion": "nervous",
        "intensity": 0.6,
    },
    "ProsodySpec": {
        "schema_version": "0.1",
        "rate": 1.1,
        "pause_ms": 300,
        "pitch_shift": 1.5,
        "hesitation": 0.4,
    },
    "TurnRecord": {
        "schema_version": "0.1",
        "turn_id": "t-001",
        "player_text": "Onde você estava às nove?",
        "dialog_act": DIALOG_ACT_ANNEX_B,
        "reply_text": "Na cozinha, ué.",
        "latency_ms": {"stt_final": 210.0, "mind": 4.0},
    },
    "DeviceProfile": {
        "schema_version": "0.1",
        "device_model": "REFERENCE-4GB",
        "ram_mb": 4096,
        "android_version": "14",
        "profile": "economy",
    },
    "PerfSample": {
        "schema_version": "0.1",
        "timestamp": "2026-11-30T14:00:00Z",
        "metric": "pss",
        "value": 1234.5,
        "unit": "MB",
    },
}


def test_every_contract_has_a_sample() -> None:
    assert set(contract_names()) == set(VALID_SAMPLES)


@pytest.mark.parametrize("contract", sorted(VALID_SAMPLES))
def test_valid_sample_passes(contract: str) -> None:
    assert validate(contract, VALID_SAMPLES[contract]) == []


@pytest.mark.parametrize("contract", sorted(VALID_SAMPLES))
def test_schema_loads(contract: str) -> None:
    assert load_schema(contract)["type"] == "object"


def test_unknown_field_is_rejected() -> None:
    doc = copy.deepcopy(CASE_SPEC_ANNEX_A)
    doc["surprise"] = True
    assert validate("CaseSpec", doc)


def test_bad_time_format_is_rejected() -> None:
    doc = copy.deepcopy(CASE_SPEC_ANNEX_A)
    doc["timeline"][0]["t"] = "9pm"
    errors = validate("CaseSpec", doc)
    assert any("timeline/0/t" in e for e in errors)


def test_case_needs_at_least_three_characters() -> None:
    doc = copy.deepcopy(CASE_SPEC_ANNEX_A)
    doc["characters"] = doc["characters"][:2]
    assert validate("CaseSpec", doc)


def test_emotion_intensity_out_of_range_is_rejected() -> None:
    doc = copy.deepcopy(DIALOG_ACT_ANNEX_B)
    doc["emotion"]["intensity"] = 1.5
    assert validate("DialogAct", doc)


def test_unknown_contract_raises() -> None:
    with pytest.raises(KeyError):
        validate("NoSuchContract", {})
