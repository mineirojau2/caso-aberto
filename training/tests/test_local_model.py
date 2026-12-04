"""The model loader stops on a missing local folder and never reaches for the hub."""

from __future__ import annotations

from pathlib import Path

import pytest

from caso_training.dialogue.boca import MODEL_ID, check_local_model_folder
from caso_training.free_dialogue.auto import DEFAULT_MODEL_PATH, main
from caso_training.free_dialogue.generated import generate_case, write_case


def test_missing_folder_stops_with_a_clear_message(tmp_path):
    missing = tmp_path / "nao_existe" / "checkpoint_epoch_2"
    with pytest.raises(FileNotFoundError) as info:
        check_local_model_folder(str(missing))
    assert str(info.value) == f"pasta do modelo não encontrada: {missing}"


def test_existing_folder_is_returned(tmp_path):
    assert check_local_model_folder(str(tmp_path)) == tmp_path


def test_only_the_pinned_base_model_can_come_from_the_hub(tmp_path):
    from caso_training.dialogue.boca import QwenGenerator

    for path in ("./modelo", "modelo", "models/ckpt", str(tmp_path / "x")):
        with pytest.raises(FileNotFoundError):
            QwenGenerator(path)
    assert MODEL_ID == "Qwen/Qwen2.5-0.5B-Instruct"


def test_cli_stops_before_loading_when_the_folder_is_missing(tmp_path, capsys):
    case_path = write_case(generate_case(1), tmp_path)
    missing = tmp_path / "sem_modelo"
    code = main(
        [
            "--case",
            str(case_path),
            "--out-dir",
            str(tmp_path / "out"),
            "--minutes",
            "0.01",
            "--answers",
            "model",
            "--model-path",
            str(missing),
        ]
    )
    assert code == 1
    assert "pasta do modelo não encontrada" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


def test_default_checkpoint_is_the_main_model():
    assert DEFAULT_MODEL_PATH.parts[-3:] == (
        "models",
        "SYNTHETIC_sft_v0_gpu_full",
        "checkpoint_epoch_2",
    )
    assert isinstance(DEFAULT_MODEL_PATH, Path)
