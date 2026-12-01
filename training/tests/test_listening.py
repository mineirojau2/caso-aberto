"""Tests for the listening test kit logic: blinding, public data, rendering and analysis."""

from __future__ import annotations

import io
import json
import wave
from typing import Any

import pytest

from caso_training.listening import (
    SAMPLE_MARK,
    analyze,
    build_plan,
    pcm_to_wav,
    private_key,
    public_samples,
    render_form,
    render_pcm,
)
from caso_training.prosody import Silence, load_voice_config, plan_segments

CASES: list[dict[str, Any]] = [
    {
        "case_id": "c01",
        "character": "celia",
        "character_label": "Célia",
        "text": "Estava na cozinha lavando a louça. Não vi ninguém no jardim.",
        "policy": {"schema_version": "0.1", "act": "deny", "emotion": "nervous", "intensity": 0.7},
        "is_lie": True,
    },
    {
        "case_id": "c02",
        "character": "lurdes",
        "character_label": "Dona Lurdes",
        "text": "Eu fechei a porta às dez.",
        "policy": {"schema_version": "0.1", "act": "reveal", "emotion": "calm", "intensity": 0.4},
        "is_lie": False,
    },
]


class FakeBackend:
    """Stands in for Piper in tests: 100 ms of audio per sentence, no model needed."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str, float]] = []

    def sample_rate_for(self, voice_id: str) -> int:
        return 1000

    def synthesize_pcm(self, text: str, voice_id: str, length_scale: float) -> bytes:
        self.calls.append((text, voice_id, length_scale))
        return b"\x01\x00" * 100


@pytest.fixture(scope="module")
def config():
    return load_voice_config()


@pytest.fixture()
def plan(config):
    return build_plan(CASES, config)


def test_plan_has_two_variants_per_case(plan) -> None:
    assert len(plan) == 2 * len(CASES)
    assert {(s.case_id, s.variant) for s in plan} == {
        (c["case_id"], v) for c in CASES for v in ("prosody", "flat")
    }


def test_sample_ids_are_stable_and_unique(config, plan) -> None:
    again = build_plan(CASES, config)
    assert [s.sample_id for s in plan] == [s.sample_id for s in again]
    assert len({s.sample_id for s in plan}) == len(plan)


def test_plan_order_does_not_follow_case_order(plan) -> None:
    ids = [s.sample_id for s in plan]
    assert ids == sorted(ids)


def test_flat_variant_uses_neutral_prosody(config, plan) -> None:
    flat = [s for s in plan if s.variant == "flat"]
    assert all(s.prosody["rate"] == config.neutral.rate for s in flat)
    assert all(s.prosody["hesitation"] == 0.0 for s in flat)


def test_public_samples_hide_condition_and_text(plan) -> None:
    public = public_samples(plan)
    serialized = json.dumps(public, ensure_ascii=False)
    for forbidden in ("is_lie", "variant", "prosody", "case_id", "c01", "louça", "flat"):
        assert forbidden not in serialized
    assert all(item["file"].startswith(f"audio/{SAMPLE_MARK}_") for item in public)


def test_private_key_maps_ids_to_conditions(plan) -> None:
    key = private_key(plan)
    assert set(key) == {s.sample_id for s in plan}
    entry = key[plan[0].sample_id]
    assert {"variant", "is_lie", "prosody", "case_id"} <= set(entry)


def test_render_pcm_length_matches_segments(plan) -> None:
    backend = FakeBackend()
    sample = next(s for s in plan if s.variant == "prosody" and s.case_id == "c01")
    pcm = render_pcm(sample.segments, backend, sample.voice_id)
    speech_samples = 100 * len(backend.calls)
    silence_samples = sum(seg.ms for seg in sample.segments if isinstance(seg, Silence))
    assert len(pcm) == 2 * (speech_samples + silence_samples)
    assert len(backend.calls) == 2  # two sentences, one call each


def test_render_uses_voice_and_length_scale(config) -> None:
    backend = FakeBackend()
    segments = plan_segments(
        "Uma frase.", {"rate": 0.8, "pause_ms": 0, "pitch_shift": 0.0, "hesitation": 0.0}
    )
    render_pcm(segments, backend, "pt-br-f1")
    assert backend.calls == [("Uma frase.", "pt-br-f1", 1.25)]


def test_pcm_to_wav_is_valid_mono_16bit(config) -> None:
    wav_bytes = pcm_to_wav(b"\x00\x00" * 50, 22050)
    with wave.open(io.BytesIO(wav_bytes), "rb") as wav:
        assert wav.getnchannels() == 1
        assert wav.getsampwidth() == 2
        assert wav.getframerate() == 22050
        assert wav.getnframes() == 50


def test_render_form_inserts_samples_once() -> None:
    template = "<script>const S = __SAMPLES__;</script>"
    html = render_form([{"id": "AB", "file": "audio/x.wav", "character": "Célia"}], template)
    assert '"id": "AB"' in html and "Célia" in html
    with pytest.raises(ValueError):
        render_form([], "no placeholder here")


def test_render_form_escapes_script_terminators() -> None:
    html = render_form([{"id": "x", "file": "a", "character": "</script>"}], "<s>__SAMPLES__</s>")
    assert "</script>" not in html.split("<s>")[1].split("</s>")[0]


def _rows(plan, answers: dict[str, tuple[str, str]]) -> list[dict[str, str]]:
    return [
        {"sample_id": sid, "naturalness": nat, "lie_guess": guess}
        for sid, (nat, guess) in answers.items()
    ]


def test_analyze_empty_returns_none_not_numbers(plan) -> None:
    result = analyze([], private_key(plan))
    for variant in ("prosody", "flat"):
        assert result["variants"][variant]["ratings"] == 0
        assert result["variants"][variant]["mean_naturalness"] is None


def test_analyze_computes_from_key(plan) -> None:
    key = private_key(plan)
    lying = next(sid for sid, e in key.items() if e["is_lie"] and e["variant"] == "prosody")
    truthful = next(sid for sid, e in key.items() if not e["is_lie"] and e["variant"] == "prosody")
    rows = _rows(plan, {lying: ("4", "sim"), truthful: ("2", "sim")})
    result = analyze(rows, key)["variants"]["prosody"]
    assert result["ratings"] == 2
    assert result["mean_naturalness"] == 3.0
    assert result["lie_yes_rate_when_lying"] == 1.0
    assert result["lie_yes_rate_when_truthful"] == 1.0


def test_analyze_skips_invalid_rows(plan) -> None:
    key = private_key(plan)
    sid = plan[0].sample_id
    rows = [
        {"sample_id": "NOPE", "naturalness": "3", "lie_guess": "sim"},
        {"sample_id": sid, "naturalness": "9", "lie_guess": "sim"},
        {"sample_id": sid, "naturalness": "x", "lie_guess": "sim"},
        {"sample_id": sid, "naturalness": "3", "lie_guess": "talvez"},
    ]
    result = analyze(rows, key)
    assert result["skipped"] == {
        "unknown_sample": 1,
        "invalid_value": 2,
        "bad_naturalness": 1,
    }
    assert all(v["ratings"] == 0 for v in result["variants"].values())
