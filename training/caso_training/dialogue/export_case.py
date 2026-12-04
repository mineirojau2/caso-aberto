"""Export one verified generated case, its interrogation script and the template dialogue.

The Android app reads the case JSON from its assets. The template dialogue is the
control output (no model); the Kotlin loop must reproduce it exactly, which is the parity check.

Usage (from training/):
    python -m caso_training.dialogue.export_case --seed 3 --out ../engine/sample/src/main/assets/dialogue/case_seed3.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from caso_training.dialogue.loop import play_case
from caso_training.dialogue.policy_rules import suspect_questions
from caso_training.world.generator import generate
from caso_training.world.verifier import verify


def build_document(seed: int) -> dict[str, Any]:
    spec = generate(seed)
    result = verify(spec)
    if not result.ok:
        raise SystemExit(f"seed {seed} does not pass the verifier")
    questions = suspect_questions(spec)
    run = play_case(spec, questions, None)
    return {
        "schema_version": "0.1",
        "marker": "SAMPLE",
        "spec": spec,
        "questions": [{"who": q.who, "minutes": q.minutes} for q in questions],
        "control_replies": [t["reply_text"] for t in run.turns],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    doc = build_document(args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {args.out} ({len(doc['questions'])} questions)")


if __name__ == "__main__":
    main()
