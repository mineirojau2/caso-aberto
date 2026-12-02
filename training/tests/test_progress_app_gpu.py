"""The progress app can run the GPU teacher, and marks its files GPU_RUN (not CPU_RUN)."""

from __future__ import annotations

from pathlib import Path

from caso_training.data_gen import progress_app as pa


class OneLine:
    name = "one-line stub (tests only)"

    def generate(self, messages: list[dict[str, str]], max_new_tokens: int) -> str:
        return "Sim."


def test_labels_map_to_the_right_teacher_and_marker() -> None:
    assert pa._label_for("gpu") == pa.GPU_LABEL
    assert pa._label_for("qwen") == pa.QWEN_LABEL
    assert pa._label_for("fixture") == pa.FIXTURE_LABEL
    assert pa._marker(pa.GPU_LABEL) == "GPU_RUN"
    assert pa._marker(pa.QWEN_LABEL) == "CPU_RUN"
    assert pa._marker(pa.FIXTURE_LABEL) == "SAMPLE"


def test_gpu_batch_writes_gpu_run_marker(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(pa, "build_teacher", lambda label: OneLine())
    session = pa.Session(pa.GPU_LABEL)
    out = tmp_path / "batch.jsonl"
    pa.run_batch_into(session, 1, out, on_pair=lambda pair: None, wait=None)
    stats = (tmp_path / "batch.stats.json").read_text(encoding="utf-8")
    assert '"marker": "GPU_RUN"' in stats


def test_gpu_model_folder_is_inside_training() -> None:
    assert pa.GPU_MODEL_DIR.name == "qwen2.5-7b-instruct-gguf"
    assert pa.GPU_MODEL_DIR.parent.name == "models"
