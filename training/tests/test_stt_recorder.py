"""Tests of consent, WAV checks and the manifest of the voice recorder (Phase 2)."""

from __future__ import annotations

import json
import math
import struct
import wave
from pathlib import Path

import pytest

from caso_training.stt import recorder as rec
from caso_training.stt.recorder import RecorderError

SCRIPT = (
    Path(__file__).resolve().parents[2]
    / "tools"
    / "recorder"
    / "prompts"
    / "perguntas_pt_br_v1.json"
)


def write_wav(
    path: Path,
    *,
    seconds: float = 1.0,
    rate: int = 16000,
    channels: int = 1,
    width: int = 2,
    amplitude: float = 8000.0,
) -> Path:
    frames = int(seconds * rate)
    max_value = 2 ** (8 * width - 1) - 1
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(width)
        wav.setframerate(rate)
        data = bytearray()
        for i in range(frames):
            raw = amplitude * math.sin(2 * math.pi * 220 * i / rate)
            value = int(max(-max_value - 1, min(max_value, raw)))
            for _ in range(channels):
                data += struct.pack("<h", value) if width == 2 else bytes([128 + value // 256])
        wav.writeframes(bytes(data))
    return path


def register(root: Path, code: str | None = None) -> dict[str, object]:
    return rec.register_volunteer(
        root,
        accepted_text="ACEITO",
        accent_region="nordeste",
        noise_profile="ambiente_leve",
        device="celular",
        age_range="30-44",
        code=code,
    )


def test_consent_word_is_required(tmp_path: Path) -> None:
    with pytest.raises(RecorderError):
        rec.register_volunteer(
            tmp_path,
            accepted_text="talvez",
            accent_region="sul",
            noise_profile="outro",
            device="outro",
        )
    assert not (tmp_path / "volunteers").exists()


def test_unknown_metadata_value_is_refused(tmp_path: Path) -> None:
    with pytest.raises(RecorderError):
        rec.register_volunteer(
            tmp_path,
            accepted_text="ACEITO",
            accent_region="marte",
            noise_profile="outro",
            device="outro",
        )


def test_volunteer_codes_increase_and_record_has_no_name(tmp_path: Path) -> None:
    first = register(tmp_path)
    second = register(tmp_path)
    assert first["code"] == "V001" and second["code"] == "V002"
    text = (tmp_path / "volunteers" / "V001.json").read_text(encoding="utf-8")
    assert "consent_text_sha256" in text and "name" not in json.loads(text)


def test_consent_changed_text_or_withdrawn_blocks_audio(tmp_path: Path) -> None:
    record = register(tmp_path)
    rec.require_consent(record)
    stale = dict(record, consent_text_sha256="0" * 64)
    with pytest.raises(RecorderError):
        rec.require_consent(stale)
    with pytest.raises(RecorderError):
        rec.require_consent(dict(record, withdrawn_at="2026-12-02T00:00:00+00:00"))


def test_inspect_accepts_a_good_recording(tmp_path: Path) -> None:
    info = rec.inspect_wav(write_wav(tmp_path / "ok.wav"))
    assert info.problems == []
    assert info.sample_rate == 16000 and info.channels == 1 and info.sample_width == 2
    assert -20 < info.peak_dbfs < -10


@pytest.mark.parametrize(
    ("kwargs", "expected"),
    [
        ({"channels": 2}, "not mono"),
        ({"rate": 8000}, "sample rate"),
        ({"width": 1}, "not 16-bit"),
        ({"seconds": 0.2}, "shorter"),
        ({"amplitude": 3.0}, "silent"),
        ({"amplitude": 40000.0}, "clipping"),
    ],
)
def test_inspect_flags_unfit_recordings(
    tmp_path: Path, kwargs: dict[str, float], expected: str
) -> None:
    info = rec.inspect_wav(write_wav(tmp_path / "bad.wav", **kwargs))  # type: ignore[arg-type]
    assert any(expected in problem for problem in info.problems), info.problems


def test_import_writes_layout_and_manifest(tmp_path: Path) -> None:
    root = tmp_path / "data"
    register(root)
    source = write_wav(tmp_path / "Q007.wav")
    row = rec.import_recording(
        root, volunteer_code="V001", number=7, source=source, script_path=SCRIPT
    )
    assert row["utt_id"] == "V001_Q007"
    assert row["wav"] == "audio/V001/Q007.wav"
    assert (root / "audio" / "V001" / "Q007.wav").exists()
    assert row["reference"].endswith("?")
    manifest = rec.read_manifest(root / "manifest.csv")
    assert [r["utt_id"] for r in manifest] == ["V001_Q007"]
    assert set(manifest[0]) == set(rec.MANIFEST_FIELDS)


def test_import_again_replaces_the_row(tmp_path: Path) -> None:
    root = tmp_path / "data"
    register(root)
    source = write_wav(tmp_path / "Q001.wav")
    rec.import_recording(root, volunteer_code="V001", number=1, source=source, script_path=SCRIPT)
    rec.import_recording(root, volunteer_code="V001", number=1, source=source, script_path=SCRIPT)
    assert len(rec.read_manifest(root / "manifest.csv")) == 1


def test_import_refuses_without_consent_or_bad_file(tmp_path: Path) -> None:
    root = tmp_path / "data"
    with pytest.raises(RecorderError):
        rec.import_recording(
            root,
            volunteer_code="V009",
            number=1,
            source=write_wav(tmp_path / "a.wav"),
            script_path=SCRIPT,
        )
    register(root)
    with pytest.raises(RecorderError):
        rec.import_recording(
            root,
            volunteer_code="V001",
            number=1,
            source=write_wav(tmp_path / "b.wav", channels=2),
            script_path=SCRIPT,
        )
    with pytest.raises(RecorderError):
        rec.import_recording(
            root,
            volunteer_code="V001",
            number=999,
            source=write_wav(tmp_path / "c.wav"),
            script_path=SCRIPT,
        )
