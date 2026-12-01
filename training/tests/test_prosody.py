"""Tests for the PolicyAction -> ProsodySpec mapping, tells and sentence planning."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from caso_training.contracts import validate
from caso_training.prosody import (
    REPO_ROOT,
    VOICE_CONFIG_PATH,
    Silence,
    Speech,
    load_voice_config,
    map_policy_to_prosody,
    neutral_prosody,
    plan_segments,
    split_sentences,
)

ACTS = ["reveal", "omit", "deflect", "deny", "get_angry", "concede"]
EMOTIONS = ["neutral", "nervous", "angry", "calm", "sad", "amused"]


@pytest.fixture(scope="module")
def config():
    return load_voice_config()


def _action(act: str = "deny", emotion: str = "nervous", intensity: float = 0.6) -> dict[str, Any]:
    return {"schema_version": "0.1", "act": act, "emotion": emotion, "intensity": intensity}


def test_default_config_loads_and_covers_every_contract_enum(config) -> None:
    assert set(config.emotions) == set(EMOTIONS)
    assert set(config.acts) == set(ACTS)
    # Every enum value of PolicyAction must be configured, or the mapping would fail at runtime.
    for act in ACTS:
        for emotion in EMOTIONS:
            spec = map_policy_to_prosody(_action(act, emotion, 0.5), "celia", config)
            assert validate("ProsodySpec", spec) == []


def test_config_file_is_valid_json_under_repo_root() -> None:
    assert VOICE_CONFIG_PATH.is_relative_to(REPO_ROOT)
    json.loads(VOICE_CONFIG_PATH.read_text(encoding="utf-8"))


def test_zero_intensity_gives_neutral_prosody_without_tells(config) -> None:
    spec = map_policy_to_prosody(_action("omit", "neutral", 0.0), None, config)
    # Only the act delta moves a neutral reply: omit adds 180 ms of pause.
    assert spec["rate"] == config.neutral.rate
    assert spec["pitch_shift"] == config.neutral.pitch_shift
    assert spec["pause_ms"] == round(config.neutral.pause_ms + 180)


def test_emotion_intensity_is_monotonic_for_nervous_reply(config) -> None:
    low = map_policy_to_prosody(_action("reveal", "nervous", 0.2), None, config)
    high = map_policy_to_prosody(_action("reveal", "nervous", 0.9), None, config)
    assert high["rate"] > low["rate"]
    assert high["pause_ms"] > low["pause_ms"]
    assert high["hesitation"] > low["hesitation"]
    assert high["pitch_shift"] > low["pitch_shift"]


def test_emotion_changes_speech_perceptibly(config) -> None:
    flat = neutral_prosody(config)
    nervous = map_policy_to_prosody(_action("reveal", "nervous", 0.8), None, config)
    # Thresholds are the minimum change treated as audible in this config, not a measured result.
    assert abs(nervous["rate"] - flat["rate"]) >= 0.1
    assert abs(nervous["pitch_shift"] - flat["pitch_shift"]) >= 1.0


def test_tells_are_deterministic(config) -> None:
    a = map_policy_to_prosody(_action("deny", "nervous", 0.7), "celia", config)
    b = map_policy_to_prosody(_action("deny", "nervous", 0.7), "celia", config)
    assert a == b


def test_tell_applies_only_to_its_character(config) -> None:
    with_tell = map_policy_to_prosody(_action("deny", "nervous", 0.7), "celia", config)
    without = map_policy_to_prosody(_action("deny", "nervous", 0.7), "lurdes", config)
    assert with_tell["hesitation"] > without["hesitation"]
    assert with_tell["pitch_shift"] != without["pitch_shift"]


def test_tell_respects_min_intensity(config) -> None:
    # celia's tell needs intensity >= 0.3; below that the tell must not change the spec.
    below = map_policy_to_prosody(_action("deny", "nervous", 0.2), "celia", config)
    no_tell = map_policy_to_prosody(_action("deny", "nervous", 0.2), "lurdes", config)
    assert below == no_tell


def test_disabled_tell_changes_nothing(config) -> None:
    action = _action("deny", "nervous", 0.9)
    assert map_policy_to_prosody(action, "lurdes", config) == map_policy_to_prosody(
        action, None, config
    )


def test_unknown_character_is_rejected(config) -> None:
    with pytest.raises(KeyError):
        map_policy_to_prosody(_action(), "ninguem", config)


def test_invalid_policy_action_is_rejected(config) -> None:
    bad = _action()
    bad["act"] = "gritar"
    with pytest.raises(ValueError, match="invalid PolicyAction"):
        map_policy_to_prosody(bad, "celia", config)


def test_extreme_values_are_clamped_into_contract(config) -> None:
    spec = map_policy_to_prosody(_action("get_angry", "angry", 1.0), "seu_ary", config)
    assert validate("ProsodySpec", spec) == []
    assert spec["rate"] <= 1.5 and spec["pitch_shift"] <= 6


def test_invalid_voice_config_is_rejected(tmp_path: Path) -> None:
    raw = json.loads(VOICE_CONFIG_PATH.read_text(encoding="utf-8"))
    broken = copy.deepcopy(raw)
    broken["emotions"]["nervous"]["rate"] = 9.0
    path = tmp_path / "voice.json"
    path.write_text(json.dumps(broken), encoding="utf-8")
    with pytest.raises(ValueError, match="invalid voice config"):
        load_voice_config(path)


def test_voice_config_rejects_unknown_key(tmp_path: Path) -> None:
    raw = json.loads(VOICE_CONFIG_PATH.read_text(encoding="utf-8"))
    raw["surprise"] = True
    path = tmp_path / "voice.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError):
        load_voice_config(path)


def test_split_sentences_keeps_punctuation() -> None:
    assert split_sentences("Na cozinha, ué. Não vi ninguém!  ") == [
        "Na cozinha, ué.",
        "Não vi ninguém!",
    ]


def test_plan_segments_streams_sentence_by_sentence() -> None:
    prosody = {"rate": 1.1, "pause_ms": 300, "pitch_shift": 1.5, "hesitation": 0.5}
    segments = plan_segments("Estava na cozinha. Lavando a louça.", prosody)
    speech = [s for s in segments if isinstance(s, Speech)]
    assert [s.text for s in speech] == ["Estava na cozinha.", "Lavando a louça."]
    assert speech[0].length_scale == round(1 / 1.1, 3)
    assert segments[0] == Silence(300)  # leading pause
    assert Silence(150 + 200) in segments  # half pause plus hesitation gap


def test_plan_segments_without_pauses_has_only_speech() -> None:
    prosody = {"rate": 1.0, "pause_ms": 0, "pitch_shift": 0.0, "hesitation": 0.0}
    segments = plan_segments("Uma frase só.", prosody)
    assert segments == [Speech("Uma frase só.", 1.0, 0.0)]


def test_plan_segments_rejects_empty_text() -> None:
    prosody = {"rate": 1.0, "pause_ms": 0, "pitch_shift": 0.0, "hesitation": 0.0}
    with pytest.raises(ValueError):
        plan_segments("   ", prosody)
