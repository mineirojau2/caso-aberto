"""Validation-only grid for the Phase 6 policy (never the test pool).

For each setting (a JSON object of MindConfig overrides, one per line in the grid file), trains
the learned policy with several training seeds and reports the mean per-style detective win rate,
its spread (max - min), and each style's win rate. Writes one CSV row per setting.

Run from training/:  python -m caso_training.mind.val_grid --grid grid.txt
"""

from __future__ import annotations

import argparse
import csv
import dataclasses
import json
from pathlib import Path

import numpy as np

from .config import MindConfig
from .sweep import DEFAULT_CONFIG, evaluate_setting

DEFAULT_OUT = Path(__file__).resolve().parents[2] / "reports"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grid", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    args = parser.parse_args()
    base = MindConfig.from_json(args.config)
    rows: list[dict[str, object]] = []
    for line in args.grid.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        setting = json.loads(line)
        cfg = dataclasses.replace(base, **setting)
        per_seed = [evaluate_setting(cfg, s) for s in args.seeds]
        row: dict[str, object] = {"setting": json.dumps(setting, sort_keys=True)}
        for metric in ("mean", "spread"):
            vals = [p[metric] for p in per_seed]
            row[f"{metric}_avg"] = round(float(np.mean(vals)), 4)
            row[f"{metric}_sd"] = round(float(np.std(vals)), 4)
        for style in cfg.styles:
            vals = [p[f"win_{style}"] for p in per_seed]
            row[f"win_{style}_avg"] = round(float(np.mean(vals)), 4)
        rows.append(row)
        print(row, flush=True)
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / "SYNTHETIC_SAMPLE_phase6gen_val_grid_v2.csv"
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
