"""Configuration of the Phase 6 simulation, loaded from a JSON file (no magic numbers in code)."""

from __future__ import annotations

import json
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class MindConfig:
    """Knobs of the simulated game and of the offline reinforcement learning loop."""

    seed: int = 20261201
    max_turns: int = 10
    early_accuse_actions: int = 3
    forget_p: float = 0.1
    witness_reveal_p: float = 0.6
    concede_reveal_p: float = 0.5
    angry_silence_intensity: float = 0.7
    angry_destroy_intensity: float = 0.9
    memory_alpha: float = 0.2
    use_memory: bool = True
    target_win_rate: float = 0.5
    adaptation_tolerance: float = 0.1
    early_penalty: float = 1.0
    impossible_penalty: float = 2.0
    calibration_weight: float = 2.0
    hidden_size: int = 32
    learning_rate: float = 0.01
    batch_size: int = 32
    train_steps: int = 300
    entropy_beta: float = 0.01
    intensity_sigma: float = 0.15
    eval_games_per_style: int = 400
    adaptation_games: int = 200
    adaptation_window: int = 25
    styles: tuple[str, ...] = (
        "metodico",
        "agressivo",
        "aleatorio",
        "focado_horarios",
        "focado_motivos",
    )

    @classmethod
    def from_json(cls, path: Path) -> MindConfig:
        """Load a config file. Unknown keys are an error, so typos cannot pass silently."""
        raw: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        known = {f.name for f in fields(cls)}
        unknown = sorted(set(raw) - known)
        if unknown:
            raise ValueError(f"unknown config keys in {path}: {unknown}")
        if "styles" in raw:
            raw["styles"] = tuple(raw["styles"])
        return cls(**raw)
