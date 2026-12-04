"""Tests for the GPU teacher generator (distillation, step 2). No model is loaded: a stand-in
teacher echoes the act's content, and a second one returns nothing, to test the fallback path."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from caso_training.free_gen.generate import (
    LlamaTeacher,
    cases_from_seeds,
    main,
    records_for_case,
    run_generation,
)
from caso_training.free_gen.screen import start_problem


class EchoTeacher:
    """Returns the 'Conteúdo a comunicar' of the prompt, without the final dot. Tests only."""

    name = "echo (tests only)"

    def generate(self, messages: list[dict[str, str]], max_new_tokens: int) -> str:
        for line in messages[-1]["content"].splitlines():
            prefix = "Conteúdo a comunicar: "
            if line.startswith(prefix):
                return line[len(prefix) : -1] if line.endswith(".") else line[len(prefix) :]
        return ""


class EmptyTeacher:
    """Always returns nothing, so every line needs the template fallback. Tests only."""

    name = "empty (tests only)"

    def generate(self, messages: list[dict[str, str]], max_new_tokens: int) -> str:
        return ""


def _cases(start: int = 0, count: int = 6) -> list[tuple[int, dict[str, Any]]]:
    cases, _ = cases_from_seeds(start, count)
    assert cases, "the seeds used by these tests must give verified cases"
    return cases


def test_cases_from_seeds_returns_only_verified_cases() -> None:
    cases, rejected = cases_from_seeds(0, 6)
    assert len(cases) + rejected == 6
    assert all(spec["seed"] == seed for seed, spec in cases)


def test_records_follow_the_screen_schema(tmp_path: Path) -> None:
    seed, spec = _cases()[0]
    rows, stats = records_for_case(spec, f"case{seed:05d}", EchoTeacher(), EchoTeacher.name)
    assert stats["lines"] == len(rows) + sum(v for k, v in stats.items() if k != "lines")
    for row in rows:
        assert row["schema_version"] == "0.1"
        assert row["teacher"] == EchoTeacher.name
        assert row["rooms"] == spec["setting"]["rooms"]
        assert row["question"].startswith("Onde você estava às ")


def test_run_writes_raw_screen_and_manifest(tmp_path: Path) -> None:
    manifest = run_generation(_cases(), EchoTeacher(), tmp_path / "run")
    out = tmp_path / "run"
    assert (out / "SYNTHETIC_free_gen_raw.jsonl").exists()
    assert (out / "screen" / "SYNTHETIC_free_accepted.jsonl").exists()
    assert (
        manifest["raw_records"] == manifest["screen"]["accepted"] + manifest["screen"]["rejected"]
    )
    saved = json.loads((out / "SYNTHETIC_free_gen.manifest.json").read_text(encoding="utf-8"))
    assert saved["teacher"] == EchoTeacher.name
    assert saved["marker"] == "SYNTHETIC"
    assert saved["lines"] == saved["raw_records"] + sum(saved["left_out"].values())


def test_teacher_that_always_fails_leaves_nothing_to_screen(tmp_path: Path) -> None:
    manifest = run_generation(_cases(), EmptyTeacher(), tmp_path / "run")
    assert manifest["raw_records"] == 0
    assert manifest["left_out"]["failed_checks"] == manifest["lines"]
    assert manifest["screen"]["accepted"] == 0


def test_llama_teacher_refuses_a_missing_folder(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="pasta do modelo"):
        LlamaTeacher(tmp_path / "nao_existe")


def test_llama_teacher_refuses_a_folder_without_the_q6k_shard(tmp_path: Path) -> None:
    (tmp_path / "outro.gguf").write_bytes(b"x")
    with pytest.raises(FileNotFoundError, match="não encontrado"):
        LlamaTeacher(tmp_path)


def test_cli_refuses_a_non_empty_output_folder(tmp_path: Path) -> None:
    out = tmp_path / "run"
    out.mkdir()
    (out / "algo.txt").write_text("x", encoding="utf-8")
    assert main(["--model-dir", str(tmp_path), "--out-dir", str(out)]) == 1


def test_start_problem_explains_each_refusal(tmp_path: Path) -> None:
    model = tmp_path / "modelo"
    model.mkdir()
    out = tmp_path / "saida"
    assert (
        start_problem(str(tmp_path / "nao"), str(out), "0", "10")
        == "Pasta do modelo não encontrada."
    )
    assert start_problem(str(model), "", "0", "10") == "Escolha a pasta de saída."
    assert start_problem(str(model), str(out), "0", "0") is not None
    assert start_problem(str(model), str(out), "abc", "10") is not None
    assert start_problem(str(model), str(out), "0", "10") is None
    out.mkdir()
    (out / "x").write_text("x", encoding="utf-8")
    assert "já tem arquivos" in str(start_problem(str(model), str(out), "0", "10"))
