"""Tests for the Phase 5 distillation formatting, config validation and export manifest."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from caso_training.distill.format import to_sft_record, write_sft
from caso_training.distill.train import TrainConfig, build_plan, load_config
from caso_training.export.manifest import build_manifest, sha256_file, write_manifest

REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"


def _pair(accepted: bool) -> dict[str, object]:
    return {
        "pair_id": "p1",
        "accepted": accepted,
        "target": "Eu estava na cozinha às 21:10." if accepted else None,
        "messages": [
            {"role": "system", "content": "sys"},
            {"role": "user", "content": "usr"},
        ],
    }


def test_sft_record_appends_teacher_line_as_assistant() -> None:
    record = to_sft_record(_pair(True))  # type: ignore[arg-type]
    assert record["messages"][-1] == {
        "role": "assistant",
        "content": "Eu estava na cozinha às 21:10.",
    }
    assert [m["role"] for m in record["messages"]] == ["system", "user", "assistant"]


def test_rejected_pair_cannot_become_training_data() -> None:
    with pytest.raises(ValueError, match="not accepted"):
        to_sft_record(_pair(False))  # type: ignore[arg-type]


def test_write_sft_keeps_only_accepted(tmp_path: Path) -> None:
    src = tmp_path / "pairs.jsonl"
    rows = [_pair(True), _pair(False)]
    src.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    count = write_sft(src, tmp_path / "sft.jsonl")
    assert count == 1


def _config(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "base_model": "Qwen/Qwen2.5-0.5B-Instruct",
        "base_revision": REVISION,
        "learning_rate": 0.0001,
        "epochs": 2,
        "batch_size": 8,
        "max_seq_len": 512,
        "seed": 5,
        "dataset": "reports/SAMPLE_phase5_pairs.jsonl",
        "val_fraction": 0.1,
    }
    base.update(overrides)
    return base


def test_config_loads_and_plan_is_marked_plan_only(tmp_path: Path) -> None:
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(_config()), encoding="utf-8")
    config = load_config(path)
    plan = build_plan(config, dataset_lines=100)
    assert plan["marker"] == "PLAN_ONLY"
    assert plan["train_records_estimate"] == 90


def test_config_refuses_unapproved_base(tmp_path: Path) -> None:
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(_config(base_model="some/other-model")), encoding="utf-8")
    with pytest.raises(ValueError, match="approved list"):
        load_config(path)


def test_config_refuses_short_revision() -> None:
    config = TrainConfig(**_config(base_revision="abc"))  # type: ignore[arg-type]
    assert any("40-character" in e for e in config.validate())


def test_manifest_hash_matches_hashlib(tmp_path: Path) -> None:
    artefact = tmp_path / "model.bin"
    artefact.write_bytes(b"caso aberto test bytes")
    expected = hashlib.sha256(b"caso aberto test bytes").hexdigest()
    assert sha256_file(artefact) == expected
    manifest = build_manifest(artefact, "Qwen/Qwen2.5-0.5B-Instruct", REVISION, "none")
    assert manifest["sha256"] == expected
    assert manifest["bytes"] == len(b"caso aberto test bytes")
    out = tmp_path / "manifest.json"
    write_manifest(manifest, out)
    assert json.loads(out.read_text(encoding="utf-8"))["sha256"] == expected
