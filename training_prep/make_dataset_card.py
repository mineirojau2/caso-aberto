#!/usr/bin/env python3
"""Write the dataset card for a merged SFT set, following docs/dataset_cards/TEMPLATE.md.

Every number comes from the merge manifest or from the raw batch files passed in; nothing is typed
by hand. Fields that no file can supply (teacher approval, pipeline commit, generation seed, human
review) are written as "not recorded" unless passed on the command line, so the card never claims
a review that did not happen. The card is marked SYNTHETIC because the pairs come from a teacher
model (CLAUDE.md rule 1).

Usage (from training_prep/)::

    python3 make_dataset_card.py --manifest merged.manifest.json --name sft_v0 \\
        --batch BATCH.jsonl [--batch MORE.jsonl] --out ../docs/dataset_cards/SYNTHETIC_sft_v0.md \\
        [--teacher-approval REF] [--pipeline-commit HASH] [--generation-seed N] [--human-review TEXT]
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

CARD_VERSION = "0.1"
NOT_RECORDED = "not recorded"


def issue_codes(batch_paths: list[Path]) -> Counter[str]:
    """Count rejection reasons (the part of each issue before ':') over raw batch rows, before dedup."""
    counts: Counter[str] = Counter()
    for path in batch_paths:
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            if record.get("accepted"):
                continue
            for issue in record.get("issues", []) or [NOT_RECORDED]:
                counts[str(issue).split(":", 1)[0].strip()] += 1
    return counts


def pass_rates(manifest: dict[str, Any]) -> list[str]:
    rates = []
    for src in manifest.get("sources", []):
        stats = src.get("stats") or {}
        if stats.get("pass_rate") is not None:
            rates.append(f"{src['file']}: {stats['pass_rate']}")
    return rates


def render(manifest: dict[str, Any], args: argparse.Namespace, issues: Counter[str]) -> str:
    totals = manifest.get("totals", {})
    split = manifest.get("split", {})
    sources = manifest.get("sources", [])
    teachers = ", ".join(manifest.get("written_teachers", [])) or NOT_RECORDED
    versions = ", ".join(manifest.get("written_pair_versions", [])) or NOT_RECORDED
    read = sum(s.get("records", 0) for s in sources)
    accepted_written = totals.get("written_accepted", 0)
    written = totals.get("written", 0)
    rate = f"{100 * accepted_written / written:.1f}%" if written else "n/a"
    rejections = "; ".join(f"{k}: {v}" for k, v in issues.most_common()) or "none in the batch files given"
    source_rows = "\n".join(
        f"| `{s['file']}` | {s['records']} | `{s['sha256'][:12]}` | {', '.join(s['pair_versions'].keys())} | {', '.join(s['teachers'].keys())} |"
        for s in sources
    )
    rates = "; ".join(pass_rates(manifest)) or "not in the .stats.json files"
    seeds_note = f"{manifest.get('unique_seeds', 0)} case seeds kept after dedup"
    return f"""# Dataset card: {args.name}

Marker: `SYNTHETIC`. Teacher-generated pairs; this card reports the pipeline, not a model result (CLAUDE.md rule 1).
Card version: {CARD_VERSION}. Generated from the merge manifest; the manifest sha256 is `{args.manifest_sha[:12]}`.

## Origin

- Cases: Phase 3 generator, {seeds_note}; verifier pass rate: {rates}.
- Source batches: {len(sources)} file(s), listed below.
- Teacher: {teachers}. Pinned revision and licence: see `docs/third_party.md`.
- Teacher approval: {manifest.get('teacher_approval') or args.teacher_approval}.
- Generator version (`pair_version`): {versions}.
- Pipeline commit: {args.pipeline_commit}. Generation RNG seed: {args.generation_seed}.

| File | Records | sha256 | pair_version | teacher |
| --- | --- | --- | --- | --- |
{source_rows}

## Size and filters

| Item | Value |
| --- | --- |
| Pair records read (before dedup) | {read} |
| Duplicates dropped, key (seed, speaker) | {totals.get('duplicates_dropped', 0)} |
| Unique pairs written | {written} |
| Accepted among written | {accepted_written} ({rate}) |
| Rejected pairs left out of the training set | {totals.get('rejected_not_written', 0)} |
| Partial last lines skipped | {totals.get('partial_tail_skipped', 0)} |
| Train records (SFT, accepted only) | {manifest.get('sft', {}).get('records', NOT_RECORDED)} |
| Held-out test pairs (5%, by case seed) | {split.get('test_pairs', 0)} pairs, {split.get('test_seeds', 0)} seeds |

Rejections by reason (rows in the batch files given, before dedup): {rejections}.

Training set: accepted pairs only, from the train split. The test split is written to its own file and never enters training; the split is by case seed, so every suspect of one case is on the same side. Training records are chat format (`caso_training.distill.format`), assistant = teacher line.

Filters: fiscal decision on the act, `check_reply` (rooms, times, length, persona), minimum words, not cut off, no repeated sentence, no question in a statement act, secret leak check (see `training/caso_training/data_gen/filters.py`).

## Limits

- The fact check is a lexical check of rooms and times, not a check of meaning or negation (ADR 0009).
- Character sheets come from placeholder pools (`data_gen/sheets.py`), not from Fase 7 character work.
- Human review: {args.human_review}.
- The split is by seed only; near-duplicate text across seeds is not measured.

## Reproduce

```
cd training_prep
python3 merge_batches.py {' '.join(sources and [s['file'] for s in sources] or ['BATCH.jsonl'])} --out merged.jsonl \\
    --manifest merged.manifest.json --accepted-only --sft-out merged_sft.jsonl \\
    --test-out merged_test.jsonl --test-fraction 0.05 --require-single-version
```
"""


def main(argv: list[str] | None = None) -> int:
    import hashlib

    parser = argparse.ArgumentParser(description="Write the dataset card for a merged SFT set.")
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--name", required=True, help="short name, e.g. sft_v0")
    parser.add_argument("--batch", action="append", default=[], type=Path, help="raw batch file (repeatable) for rejection reasons")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--teacher-approval", default=NOT_RECORDED)
    parser.add_argument("--pipeline-commit", default=NOT_RECORDED)
    parser.add_argument("--generation-seed", default=NOT_RECORDED)
    parser.add_argument("--human-review", default="pending, no reviewer recorded")
    parser.add_argument("--note", action="append", default=[], help="extra note appended to the card (repeatable)")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)
    if args.out.exists() and not args.overwrite:
        parser.error(f"{args.out.name} exists; pass --overwrite")
    raw = args.manifest.read_bytes()
    manifest = json.loads(raw.decode("utf-8"))
    args.manifest_sha = hashlib.sha256(raw).hexdigest()
    text = render(manifest, args, issue_codes(args.batch))
    if args.note:
        text += "\n## Notes\n\n" + "".join(f"- {n}\n" for n in args.note)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8", newline="\n")
    print(f"card written: {args.out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
