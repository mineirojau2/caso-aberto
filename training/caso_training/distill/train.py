"""Training configuration and run plan for the distilled Boca (scaffolding, not run).

The config is validated here and written next to the dataset, so a run can be reviewed
before any compute is spent. ``build_plan`` never imports torch and never downloads weights.
The training loop is deliberately not implemented yet: it waits for an approved teacher,
a real dataset, and the founder's go-ahead (CLAUDE.md rules 10 and 11).
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

ALLOWED_BASES = ("Qwen/Qwen2.5-0.5B-Instruct",)


@dataclass(frozen=True)
class TrainConfig:
    base_model: str
    base_revision: str
    learning_rate: float
    epochs: int
    batch_size: int
    max_seq_len: int
    seed: int
    dataset: str
    val_fraction: float

    def validate(self) -> list[str]:
        errors: list[str] = []
        if self.base_model not in ALLOWED_BASES:
            errors.append(f"base_model {self.base_model!r} is not on the approved list")
        if len(self.base_revision) != 40:
            errors.append("base_revision must be a full 40-character commit")
        if not 0 < self.learning_rate < 1:
            errors.append("learning_rate must be in (0, 1)")
        if self.epochs < 1 or self.batch_size < 1 or self.max_seq_len < 16:
            errors.append("epochs, batch_size and max_seq_len are out of range")
        if not 0 < self.val_fraction < 0.5:
            errors.append("val_fraction must be in (0, 0.5)")
        return errors


def load_config(path: Path) -> TrainConfig:
    raw: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    config = TrainConfig(**raw)
    errors = config.validate()
    if errors:
        raise ValueError("; ".join(errors))
    return config


def build_plan(config: TrainConfig, dataset_lines: int) -> dict[str, Any]:
    """What a run would do, written to a file for review. It does not train anything."""
    return {
        "marker": "PLAN_ONLY",
        "config": asdict(config),
        "dataset_records": dataset_lines,
        "train_records_estimate": int(dataset_lines * (1 - config.val_fraction)),
        "status": "not run: training loop not implemented; awaiting approval",
    }
