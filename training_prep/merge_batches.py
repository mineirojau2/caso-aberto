#!/usr/bin/env python3
"""Merge approved pair batches into one JSONL, with provenance and no repeated seeds.

Each input is a batch file written by ``caso_training.data_gen`` (one pair per line, see
``pairs.py``). The merge:

- keeps every line unchanged, and adds a ``provenance`` object: the source file name, its
  SHA-256, the line number, the pair version and teacher of that line, and the SHA-256 and
  marker of the batch's ``.stats.json`` when it exists;
- keeps one pair per ``(seed, speaker)``. A case seed has several pairs on purpose (one per
  suspect), so the seed alone is not the key. The first occurrence in the order given is kept;
  every later one is listed in the manifest with its source, and whether its content is identical;
- reads only stdlib JSON, writes through a temporary file, and never overwrites without
  ``--overwrite``;
- can skip an unparseable LAST line (a batch still being written) with ``--skip-partial-tail``.
  Any other bad line stops the merge.

Output is deterministic: the same inputs and options give the same bytes.

Usage (from this folder)::

    python3 merge_batches.py BATCH1.jsonl BATCH2.jsonl --out merged.jsonl \\
        --manifest merged.manifest.json [--accepted-only] [--sft-out sft.jsonl] \\
        [--require-single-version] [--skip-partial-tail] [--overwrite]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Any

MERGE_VERSION = "0.1"
SFT_VERSION = "0.1"  # same record format as caso_training.distill.format
REQUIRED_FIELDS = ("pair_id", "seed", "speaker", "pair_version", "accepted", "messages", "target", "teacher")


class MergeError(Exception):
    """A problem that stops the merge; the message names the file and line."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def content_hash(pair: dict[str, Any]) -> str:
    payload = {"act": pair.get("act"), "messages": pair.get("messages"), "target": pair.get("target")}
    text = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def in_test_split(seed: int, test_fraction: float) -> bool:
    """Deterministic split by case seed: every pair of one case lands on the same side."""
    if test_fraction <= 0:
        return False
    digest = hashlib.sha256(f"split:{seed}".encode("ascii")).digest()
    return int.from_bytes(digest[:8], "big") / 2**64 < test_fraction


def stats_path_for(batch: Path) -> Path:
    """``batch_x.jsonl`` -> ``batch_x.stats.json`` (the naming used by progress_app)."""
    return batch.with_name(batch.name[: -len(".jsonl")] + ".stats.json") if batch.name.endswith(".jsonl") else batch.with_suffix(".stats.json")


def read_batch(path: Path, skip_partial_tail: bool) -> tuple[list[tuple[int, dict[str, Any]]], bool]:
    """Return (line number, record) pairs and whether a partial last line was skipped."""
    raw = path.read_bytes()
    ends_with_newline = raw.endswith(b"\n") or raw == b""
    lines = raw.split(b"\n")
    if lines and lines[-1] == b"":
        lines.pop()
    records: list[tuple[int, dict[str, Any]]] = []
    skipped_tail = False
    for lineno, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            is_last = lineno == len(lines)
            if is_last and not ends_with_newline and skip_partial_tail:
                skipped_tail = True
                break
            raise MergeError(f"{path.name}:{lineno}: not valid JSON ({exc})") from exc
        records.append((lineno, record))
    return records, skipped_tail


def check_record(record: Any, source: str, lineno: int) -> None:
    where = f"{source}:{lineno}"
    if not isinstance(record, dict):
        raise MergeError(f"{where}: a pair must be a JSON object")
    missing = [field for field in REQUIRED_FIELDS if field not in record]
    if missing:
        raise MergeError(f"{where}: missing fields {missing}")
    seed = record["seed"]
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise MergeError(f"{where}: seed must be an integer")
    if not isinstance(record["accepted"], bool):
        raise MergeError(f"{where}: accepted must be true or false")
    if not isinstance(record["messages"], list):
        raise MergeError(f"{where}: messages must be a list")
    if record["accepted"] and not record["target"]:
        raise MergeError(f"{where}: accepted pair without a target")


def load_stats(batch: Path) -> dict[str, Any] | None:
    stats = stats_path_for(batch)
    if not stats.is_file():
        return None
    data = json.loads(stats.read_text(encoding="utf-8"))
    return {
        "file": stats.name,
        "sha256": sha256_file(stats),
        "marker": data.get("marker"),
        "teacher": data.get("teacher"),
        "pass_rate": data.get("pass_rate"),
    }


def merge(
    inputs: list[Path],
    *,
    accepted_only: bool = False,
    skip_partial_tail: bool = False,
    require_single_version: bool = False,
    test_fraction: float = 0.0,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Return the merged records and the manifest. Writes nothing."""
    kept_by_key: dict[tuple[int, str], dict[str, Any]] = {}
    pair_id_key: dict[str, tuple[int, str]] = {}
    out_records: list[dict[str, Any]] = []
    dropped: list[dict[str, Any]] = []
    sources: list[dict[str, Any]] = []
    totals: Counter[str] = Counter()

    for path in inputs:
        if not path.is_file():
            raise MergeError(f"{path.name}: not a file")
        records, skipped_tail = read_batch(path, skip_partial_tail)
        file_sha = sha256_file(path)
        stats = load_stats(path)
        versions: Counter[str] = Counter()
        teachers: Counter[str] = Counter()
        for lineno, record in records:
            check_record(record, path.name, lineno)
            totals["input_records"] += 1
            versions[str(record["pair_version"])] += 1
            teachers[str(record["teacher"])] += 1
            key = (record["seed"], str(record["speaker"]))
            if record["pair_id"] in pair_id_key and pair_id_key[record["pair_id"]] != key:
                raise MergeError(f"{path.name}:{lineno}: pair_id {record['pair_id']} is used for another seed or speaker")
            if accepted_only and not record["accepted"]:
                totals["rejected_not_written"] += 1
                continue
            where = {"source_file": path.name, "source_line": lineno}
            if key in kept_by_key:
                kept = kept_by_key[key]
                dropped.append(
                    {
                        "seed": key[0],
                        "speaker": key[1],
                        "kept": kept["where"],
                        "dropped": where,
                        "kept_pair_version": kept["pair_version"],
                        "dropped_pair_version": str(record["pair_version"]),
                        "identical_content": kept["content_hash"] == content_hash(record),
                    }
                )
                totals["duplicates_dropped"] += 1
                continue
            kept_by_key[key] = {
                "where": where,
                "pair_version": str(record["pair_version"]),
                "content_hash": content_hash(record),
            }
            pair_id_key[record["pair_id"]] = key
            provenance: dict[str, Any] = {
                "merge_version": MERGE_VERSION,
                "source_file": path.name,
                "source_sha256": file_sha,
                "source_line": lineno,
                "pair_version": str(record["pair_version"]),
                "teacher": record["teacher"],
            }
            if stats is not None:
                provenance["stats"] = {"file": stats["file"], "sha256": stats["sha256"], "marker": stats["marker"]}
            out = dict(record)
            out["provenance"] = provenance
            out_records.append(out)
            totals["written"] += 1
            totals["written_accepted" if record["accepted"] else "written_rejected"] += 1

        if skipped_tail:
            totals["partial_tail_skipped"] += 1
        sources.append(
            {
                "file": path.name,
                "bytes": path.stat().st_size,
                "sha256": file_sha,
                "records": len(records),
                "pair_versions": dict(sorted(versions.items())),
                "teachers": dict(sorted(teachers.items())),
                "partial_tail_skipped": skipped_tail,
                "stats": stats,
            }
        )

    written_versions = sorted({r["provenance"]["pair_version"] for r in out_records})
    if require_single_version and len(written_versions) > 1:
        raise MergeError(f"more than one pair_version in the output: {written_versions}")

    test_records = [r for r in out_records if in_test_split(r["seed"], test_fraction)]
    test_ids = {r["pair_id"] for r in test_records}
    train_records = [r for r in out_records if r["pair_id"] not in test_ids]
    if test_records:
        test_seeds = {r["seed"] for r in test_records}
        train_seeds = {r["seed"] for r in train_records}
        if test_seeds & train_seeds:
            raise MergeError("a case seed landed on both sides of the split")
    manifest = {
        "merge_version": MERGE_VERSION,
        "options": {
            "accepted_only": accepted_only,
            "skip_partial_tail": skip_partial_tail,
            "require_single_version": require_single_version,
            "test_fraction": test_fraction,
            "split_key": "seed",
            "dedup_key": ["seed", "speaker"],
            "dedup_policy": "first occurrence in the order given is kept",
        },
        "sources": sources,
        "totals": dict(sorted(totals.items())),
        "written_pair_versions": written_versions,
        "written_teachers": sorted({r["provenance"]["teacher"] for r in out_records}),
        "duplicates_dropped": dropped,
        "unique_seeds": len({r["seed"] for r in out_records}),
        "unique_pairs": len(out_records),
        "split": {
            "train_pairs": len(train_records),
            "test_pairs": len(test_records),
            "train_accepted": sum(1 for r in train_records if r["accepted"]),
            "test_accepted": sum(1 for r in test_records if r["accepted"]),
            "test_seeds": len({r["seed"] for r in test_records}),
        },
    }
    return train_records, manifest, test_records


def sft_record(pair: dict[str, Any]) -> dict[str, Any]:
    """Same record as caso_training.distill.format.to_sft_record."""
    messages = [{"role": m["role"], "content": m["content"]} for m in pair["messages"]]
    messages.append({"role": "assistant", "content": str(pair["target"])})
    return {"sft_version": SFT_VERSION, "pair_id": pair["pair_id"], "messages": messages}


def write_atomic(path: Path, lines: list[str]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as fh:
        fh.writelines(lines)
    os.replace(tmp, path)
    return sha256_file(path)


def run(args: argparse.Namespace) -> dict[str, Any]:
    outputs = [args.out, args.manifest] + [p for p in (args.sft_out, args.test_out) if p]
    for target in outputs:
        if target.exists() and not args.overwrite:
            raise MergeError(f"{target.name} exists; pass --overwrite to replace it")
    resolved_inputs = {p.resolve() for p in args.inputs}
    if any(o.resolve() in resolved_inputs for o in outputs):
        raise MergeError("an output path is also an input")

    records, manifest, test_records = merge(
        args.inputs,
        accepted_only=args.accepted_only,
        skip_partial_tail=args.skip_partial_tail,
        require_single_version=args.require_single_version,
        test_fraction=args.test_fraction,
    )
    lines = [json.dumps(r, ensure_ascii=False) + "\n" for r in records]
    manifest["output"] = {"file": args.out.name, "sha256": write_atomic(args.out, lines), "records": len(records)}
    if args.test_out:
        test_lines = [json.dumps(r, ensure_ascii=False) + "\n" for r in test_records]
        manifest["test"] = {"file": args.test_out.name, "sha256": write_atomic(args.test_out, test_lines), "records": len(test_records)}
    if args.sft_out:
        # Training records come from the train split only; the test split never enters training.
        sft_lines = [
            json.dumps(sft_record(r), ensure_ascii=False) + "\n" for r in records if r["accepted"] and r["target"]
        ]
        manifest["sft"] = {"file": args.sft_out.name, "sha256": write_atomic(args.sft_out, sft_lines), "records": len(sft_lines)}
    manifest["teacher_approval"] = args.teacher_approval or None
    manifest_text = json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    write_atomic(args.manifest, [manifest_text])
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Merge pair batches with provenance; one pair per (seed, speaker).")
    parser.add_argument("inputs", nargs="+", type=Path, help="batch .jsonl files, in the order to keep first occurrences")
    parser.add_argument("--out", required=True, type=Path, help="merged .jsonl to write")
    parser.add_argument("--manifest", required=True, type=Path, help="manifest .json to write")
    parser.add_argument("--sft-out", type=Path, help="optional chat-format records of the accepted pairs")
    parser.add_argument("--accepted-only", action="store_true", help="drop rejected pairs before the merge")
    parser.add_argument("--skip-partial-tail", action="store_true", help="skip an unparseable last line (batch still being written)")
    parser.add_argument("--require-single-version", action="store_true", help="fail if the output mixes pair versions")
    parser.add_argument("--test-fraction", type=float, default=0.0, help="share of case seeds held out for test, e.g. 0.05")
    parser.add_argument("--test-out", type=Path, help="jsonl with the held-out pairs (never used for training)")
    parser.add_argument("--teacher-approval", default="", help="approval reference for the teacher, stored in the manifest")
    parser.add_argument("--overwrite", action="store_true", help="replace existing outputs")
    args = parser.parse_args(argv)
    try:
        manifest = run(args)
    except MergeError as exc:
        print(f"merge stopped: {exc}", file=sys.stderr)
        return 2
    totals = manifest["totals"]
    print(
        f"written {totals.get('written', 0)} pairs from {len(args.inputs)} file(s); "
        f"duplicates dropped {totals.get('duplicates_dropped', 0)}; "
        f"unique seeds {manifest['unique_seeds']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
