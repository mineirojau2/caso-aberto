"""Tests of the WER runner with a fake engine (Phase 2). No real results are produced here."""

from __future__ import annotations

import json
import math
import struct
import sys
import wave
from datetime import date
from pathlib import Path

import pytest

from caso_training.stt import recorder as rec
from caso_training.stt.evaluate import EvalError, evaluate, parse_model_spec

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


def register(root: Path) -> dict[str, object]:
    return rec.register_volunteer(
        root,
        accepted_text="ACEITO",
        accent_region="nordeste",
        noise_profile="ambiente_leve",
        device="celular",
        age_range="30-44",
    )


FAKE_ENGINE = """\
import pathlib, sys
wav = pathlib.Path(sys.argv[1])
print((wav.with_suffix(".hyp")).read_text(encoding="utf-8"))
"""


def build_dataset(tmp_path: Path, *, withdraw_second: bool = False) -> Path:
    root = tmp_path / "data"
    register(root)
    register(root)
    engine = tmp_path / "fake_engine.py"
    engine.write_text(FAKE_ENGINE, encoding="utf-8")
    for code, number, reference, hypothesis in [
        ("V001", 1, "Onde você estava?", "onde você estava"),
        ("V001", 2, "Quem estava no quarto 3?", "quem estava no quarto 3"),
        ("V002", 1, "Você viu a chave?", "você viu a chave"),
    ]:
        source = write_wav(tmp_path / f"{code}_{number}.wav")
        row = rec.import_recording(
            root, volunteer_code=code, number=number, source=source, script_path=SCRIPT
        )
        wav = root / row["wav"]
        wav.with_suffix(".hyp").write_text(hypothesis, encoding="utf-8")
        assert reference and wav.exists()
    (root / "dataset.json").write_text('{"status": "SAMPLE"}', encoding="utf-8")
    if withdraw_second:
        record = rec.load_volunteer(root, "V002")
        record["withdrawn_at"] = "2026-12-02T00:00:00+00:00"
        (root / "volunteers" / "V002.json").write_text(json.dumps(record), encoding="utf-8")
    return root


def spec(name: str, engine: Path) -> str:
    return f"{name}={sys.executable} {engine} {{wav}}"


def test_parse_model_spec_requires_placeholder() -> None:
    assert parse_model_spec("a=engine {wav}").name == "a"
    with pytest.raises(EvalError):
        parse_model_spec("engine without placeholder")
    with pytest.raises(EvalError):
        parse_model_spec("=engine {wav}")


def test_evaluate_writes_marked_reports(tmp_path: Path) -> None:
    root = build_dataset(tmp_path)
    engine = tmp_path / "fake_engine.py"
    models = [
        parse_model_spec(spec("generic", engine)),
        parse_model_spec(spec("candidate", engine)),
    ]
    report = evaluate(root, models, "generic", tmp_path / "out", today=date(2026, 12, 1))
    assert report.name == "SAMPLE_WER_2026-12-01.md"
    text = report.read_text(encoding="utf-8")
    assert "SAMPLE" in text and "HOST" in text
    assert "`generic`" in text and "`candidate`" in text
    csv_text = (tmp_path / "out" / "SAMPLE_WER_utterances_2026-12-01.csv").read_text(
        encoding="utf-8"
    )
    assert csv_text.count("\n") == 1 + 2 * 3


def test_withdrawn_volunteers_are_excluded(tmp_path: Path) -> None:
    root = build_dataset(tmp_path, withdraw_second=True)
    engine = tmp_path / "fake_engine.py"
    models = [parse_model_spec(spec("generic", engine))]
    evaluate(root, models, "generic", tmp_path / "out", today=date(2026, 12, 1))
    csv_text = (tmp_path / "out" / "SAMPLE_WER_utterances_2026-12-01.csv").read_text(
        encoding="utf-8"
    )
    assert "V001_Q001" in csv_text
    assert "V002_" not in csv_text


def test_baseline_must_be_one_of_the_models(tmp_path: Path) -> None:
    root = build_dataset(tmp_path)
    engine = tmp_path / "fake_engine.py"
    with pytest.raises(EvalError):
        evaluate(root, [parse_model_spec(spec("a", engine))], "missing", tmp_path / "out")


def test_failing_engine_is_reported(tmp_path: Path) -> None:
    root = build_dataset(tmp_path)
    models = [parse_model_spec(f"broken={sys.executable} -c 'import sys; sys.exit(3)' {{wav}}")]
    with pytest.raises(EvalError):
        evaluate(root, models, "broken", tmp_path / "out")
