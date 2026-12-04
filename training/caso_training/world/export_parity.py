"""Export Python generator output for the Kotlin parity test (engine/dialogue-core).

The Kotlin port must produce the same CaseSpec 0.1 for every seed listed here, byte for
byte after JSON parsing. Output is SYNTHETIC: it is generated data, not a measurement.

Usage (from training/):
    python -m caso_training.world.export_parity --count 200 --out ../engine/dialogue-core/src/test/resources/world/python_cases.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from caso_training.world.generator import generate
from caso_training.world.verifier import verify


def build_fixture(seeds: list[int]) -> dict[str, Any]:
    cases = []
    for seed in seeds:
        spec = generate(seed)
        result = verify(spec)
        cases.append({"seed": seed, "verifier_ok": result.ok, "spec": spec})
    return {
        "marker": "SYNTHETIC",
        "generator": "caso_training.world.generator.generate",
        "cases": cases,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=200, help="seeds 0 .. count-1, plus 48213")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    seeds = list(range(args.count)) + [48213]
    fixture = build_fixture(seeds)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(fixture, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8"
    )
    ok = sum(1 for c in fixture["cases"] if c["verifier_ok"])
    print(f"wrote {args.out}: {len(seeds)} seeds, {ok} pass the Python verifier")


if __name__ == "__main__":
    main()
