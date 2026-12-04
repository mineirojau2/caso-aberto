"""Tests for the Fase 5 comparison. Fixtures are written to a temp folder; no model and no real data."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from caso_training.compare.compare import (
    CHECK_KEYS,
    SAMPLE_SIZE,
    CompareError,
    build_comparison,
    inspect_inputs,
    write_outputs,
)


def _pair_ids() -> list[str]:
    return [f"case{i:05d}-00" for i in range(SAMPLE_SIZE)]


def _check_row(pair_id: str, bad: set[str], words: int = 10) -> dict[str, object]:
    row: dict[str, object] = {"pair_id": pair_id, "words": words}
    for key in CHECK_KEYS:
        row[key] = key in bad
    return row


def _write_eval(
    eval_dir: Path,
    *,
    with_boca: bool = False,
    with_gpu: bool = False,
    sample_override: list[str] | None = None,
    drop_sft: bool = False,
) -> None:
    eval_dir.mkdir(parents=True, exist_ok=True)
    ids = _pair_ids()
    sample = sample_override if sample_override is not None else ids
    (eval_dir / "sample_ids.jsonl").write_text(
        "".join(json.dumps({"row": i, "pair_id": p}) + "\n" for i, p in enumerate(sample)),
        encoding="utf-8",
    )
    if not drop_sft:
        rows = [
            _check_row(p, {"vocative_senhor"} if i < 100 else set(), words=15)
            for i, p in enumerate(ids)
        ]
        (eval_dir / "checks_trained.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8"
        )
    rows_base = [_check_row(p, {"truncated", "vocative_senhor"}, words=21) for p in ids]
    (eval_dir / "checks_base.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows_base), encoding="utf-8"
    )
    if with_boca:
        rows_boca = [_check_row(p, set(), words=18) for p in ids]
        (eval_dir / "checks_boca_v0.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in rows_boca), encoding="utf-8"
        )
    if with_gpu:
        rows_gpu = [_check_row(p, set(), words=14) for p in ids]
        (eval_dir / "checks_gpu_full.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in rows_gpu), encoding="utf-8"
        )


def test_build_counts_rates_and_mean_words(tmp_path: Path) -> None:
    _write_eval(tmp_path / "eval")
    comp = build_comparison(tmp_path / "eval")
    by_key = {s.key: s for s in comp.systems}
    assert by_key["sft"].counts["vocative_senhor"] == 100
    assert by_key["general"].counts["truncated"] == SAMPLE_SIZE
    assert by_key["sft"].mean_words == 15.0
    assert by_key["general"].mean_words == 21.0
    assert comp.missing == ["boca_v0", "gpu_full"]


def test_table_marks_missing_boca_as_not_generated(tmp_path: Path) -> None:
    _write_eval(tmp_path / "eval")
    rows = build_comparison(tmp_path / "eval").rows()
    assert rows[0][0] == "empty"
    vocative = next(r for r in rows if r[0] == "vocative_senhor")
    assert vocative[1] == "100 (50.0%)"
    assert vocative[3] == "não gerado"
    assert rows[-1] == ["mean_words", "15.0", "21.0", "não gerado", "não gerado"]


def test_boca_included_when_present(tmp_path: Path) -> None:
    _write_eval(tmp_path / "eval", with_boca=True)
    comp = build_comparison(tmp_path / "eval")
    assert comp.missing == ["gpu_full"]
    assert {s.key for s in comp.systems} == {"sft", "general", "boca_v0"}


def test_gpu_full_included_when_present(tmp_path: Path) -> None:
    _write_eval(tmp_path / "eval", with_boca=True, with_gpu=True)
    comp = build_comparison(tmp_path / "eval")
    assert comp.missing == []
    by_key = {s.key: s for s in comp.systems}
    assert by_key["gpu_full"].mean_words == 14.0


def test_sample_mismatch_is_rejected(tmp_path: Path) -> None:
    ids = _pair_ids()
    wrong = ids[:-1] + ["case99999-00"]
    _write_eval(tmp_path / "eval", sample_override=wrong)
    with pytest.raises(CompareError, match="não bate com a amostra"):
        build_comparison(tmp_path / "eval")


def test_missing_required_system_is_rejected(tmp_path: Path) -> None:
    _write_eval(tmp_path / "eval", drop_sft=True)
    with pytest.raises(CompareError, match="falta checks_trained.jsonl"):
        build_comparison(tmp_path / "eval")


def test_inspect_reports_without_raising(tmp_path: Path) -> None:
    _write_eval(tmp_path / "eval", drop_sft=True)
    statuses = {s.key: s for s in inspect_inputs(tmp_path / "eval")}
    assert statuses["sample"].ok
    assert not statuses["sft"].ok
    assert statuses["general"].ok
    assert not statuses["boca_v0"].ok


def test_write_outputs_is_marked_synthetic(tmp_path: Path) -> None:
    _write_eval(tmp_path / "eval")
    out = tmp_path / "comparacao_SYNTHETIC_v0"
    written = write_outputs(build_comparison(tmp_path / "eval"), out)
    assert {p.name for p in written} == {
        "comparacao_SYNTHETIC_v0.csv",
        "comparacao_SYNTHETIC_v0.md",
        "comparacao_SYNTHETIC_v0.json",
    }
    md = (out / "comparacao_SYNTHETIC_v0.md").read_text(encoding="utf-8")
    assert "SYNTHETIC" in md
    assert "Não gerado ainda: boca_v0" in md
    payload = json.loads((out / "comparacao_SYNTHETIC_v0.json").read_text(encoding="utf-8"))
    assert payload["systems_missing"] == ["boca_v0", "gpu_full"]
    assert payload["sample_size"] == SAMPLE_SIZE
