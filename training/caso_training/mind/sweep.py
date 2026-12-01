"""Hyperparameter sweep for the Phase 6 policy on the VALIDATION pool (never the test pool).

Each setting trains the learned policy for several training seeds and reports the mean and the
spread (max - min) of the per-style detective win rate. Used to choose settings before the one
final test-pool run in evaluate.py.

Run from training/:  python -m caso_training.mind.sweep
"""

from __future__ import annotations

import argparse
import csv
import dataclasses
import itertools
from pathlib import Path

import numpy as np

from .cases import build_pool
from .config import MindConfig
from .evaluate import _order, run_games, summarize
from .rl import net_responder, train

DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / "configs" / "mind_phase6_gen.json"
DEFAULT_OUT = Path(__file__).resolve().parents[2] / "reports"


def evaluate_setting(cfg: MindConfig, train_seed: int) -> dict[str, float]:
    train_pool = build_pool(cfg.train_seed_start, cfg.train_cases_per_bucket)
    val_pool = build_pool(cfg.val_seed_start, cfg.val_cases_per_bucket)
    net, _ = train(cfg, train_seed, train_pool)
    rates: list[float] = []
    for idx, style in enumerate(cfg.styles):
        cases = _order(val_pool, cfg, idx, salt=1)
        played = run_games(
            lambda rng: net_responder(net, rng, cfg.intensity_sigma), style, idx, cases, cfg, 1
        )
        rates.append(summarize("learned", style, played).win_rate)
    return {
        **{f"win_{s}": r for s, r in zip(cfg.styles, rates, strict=True)},
        "mean": float(np.mean(rates)),
        "spread": max(rates) - min(rates),
        "min_style": min(rates),
        "max_style": max(rates),
    }


def sweep(
    base: MindConfig, grid: dict[str, list[object]], seeds: list[int]
) -> list[dict[str, object]]:
    keys = list(grid)
    rows: list[dict[str, object]] = []
    for values in itertools.product(*(grid[k] for k in keys)):
        setting = dict(zip(keys, values, strict=True))
        cfg = dataclasses.replace(base, **setting)  # type: ignore[arg-type]
        per_seed = [evaluate_setting(cfg, s) for s in seeds]
        row: dict[str, object] = {**setting}
        for metric in ("mean", "spread", "min_style", "max_style"):
            vals = [p[metric] for p in per_seed]
            row[f"{metric}_avg"] = round(float(np.mean(vals)), 4)
            row[f"{metric}_sd"] = round(float(np.std(vals)), 4)
        rows.append(row)
        print(row, flush=True)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    args = parser.parse_args()
    base = MindConfig.from_json(args.config)
    grid: dict[str, list[object]] = {
        "calibration_scope": ["batch", "style"],
        "calibration_weight": [2.0, 4.0],
        "train_steps": [300, 600],
    }
    rows = sweep(base, grid, args.seeds)
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / "SYNTHETIC_SAMPLE_phase6gen_val_sweep.csv"
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
