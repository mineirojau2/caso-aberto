"""Screen for teacher answers to free questions (distillation, first pipeline step).

A free question is one the detective asks outside the fixed interrogation script. The teacher
model (Qwen2.5-7B-Instruct, Q6_K GGUF; see docs/third_party.md) writes an answer. This screen
keeps only the answers that pass the same deterministic checks the text loop already uses,
``caso_training.dialogue.loop.check_reply``: room and time of the claim, length, persona break
(meta terms such as "Como uma IA"). It also rejects an exact repeat of an earlier accepted line
in the same input (``DUPLICATE_LINE``), because the teacher repeats itself when it is not checked.

The screen never calls a model and never edits an answer. It only sorts lines into accepted and
rejected files and writes a manifest with the counts. Outputs carry a marker in their file names
(``SYNTHETIC`` for teacher data, rule 1 of CLAUDE.md).

Input: one JSON object per line, schema version 0.1:

    {"schema_version": "0.1", "case_id": "case00042", "speaker": "ary",
     "question": "Onde você estava às 20:10?", "answer": "Eu estava na cozinha, às 20:10.",
     "max_words": 30, "rooms": ["cozinha", "sala", "jardim"],
     "claim": {"room": "cozinha", "t": "20:10"}, "teacher": "Qwen2.5-7B-Instruct-GGUF Q6_K @bb5d59e"}

``claim`` is null for a deflect (the character makes no statement about place or time).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from caso_training.dialogue.loop import check_reply
from caso_training.world.fiscal import Claim

SCREEN_VERSION = "0.1.0"
RECORD_SCHEMA_VERSION = "0.1"
ALLOWED_MARKERS = ("SYNTHETIC", "SAMPLE")
REQUIRED_KEYS = (
    "schema_version",
    "case_id",
    "speaker",
    "question",
    "answer",
    "max_words",
    "rooms",
    "claim",
    "teacher",
)
DUPLICATE_LINE = "DUPLICATE_LINE"
# Codes from check_reply plus the duplicate check. This is the complete list a rejection can carry.
RULES: tuple[str, ...] = (
    "EMPTY",
    "LENGTH",
    "PERSONA_BREAK",
    "ROOM_MISSING",
    "ROOM_MISMATCH",
    "TIME_MISSING",
    "TIME_MISMATCH",
    DUPLICATE_LINE,
)
_NON_WORD_RE = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True)
class FreeRecord:
    """One parsed input line. ``raw`` is the original object, written back unchanged."""

    line_no: int
    raw: dict[str, Any]
    case_id: str
    speaker: str
    answer: str
    max_words: int
    rooms: tuple[str, ...]
    claim: Claim | None
    teacher: str


def parse_record(raw: dict[str, Any], line_no: int) -> FreeRecord:
    """Validate one input object. Raises ValueError with the line number on any problem."""
    where = f"line {line_no}"
    missing = [key for key in REQUIRED_KEYS if key not in raw]
    if missing:
        raise ValueError(f"{where}: missing keys {missing}")
    if raw["schema_version"] != RECORD_SCHEMA_VERSION:
        raise ValueError(f"{where}: schema_version must be {RECORD_SCHEMA_VERSION!r}")
    for key in ("case_id", "speaker", "question", "answer", "teacher"):
        if not isinstance(raw[key], str) or not raw[key].strip():
            raise ValueError(f"{where}: '{key}' must be a non-empty string")
    max_words = raw["max_words"]
    if isinstance(max_words, bool) or not isinstance(max_words, int) or max_words <= 0:
        raise ValueError(f"{where}: 'max_words' must be a positive integer")
    rooms = raw["rooms"]
    if not isinstance(rooms, list) or not rooms or not all(isinstance(r, str) for r in rooms):
        raise ValueError(f"{where}: 'rooms' must be a non-empty list of strings")

    claim: Claim | None = None
    if raw["claim"] is not None:
        claim_obj = raw["claim"]
        if not isinstance(claim_obj, dict):
            raise ValueError(f"{where}: 'claim' must be null or an object")
        room, time = claim_obj.get("room"), claim_obj.get("t")
        if not isinstance(room, str) or not isinstance(time, str):
            raise ValueError(f"{where}: a claim needs string 'room' and 't'")
        claim = Claim(kind="presence", who=raw["speaker"], room=room, t=time)

    return FreeRecord(
        line_no=line_no,
        raw=raw,
        case_id=raw["case_id"],
        speaker=raw["speaker"],
        answer=raw["answer"],
        max_words=max_words,
        rooms=tuple(rooms),
        claim=claim,
        teacher=raw["teacher"],
    )


def load_records(path: Path) -> list[FreeRecord]:
    """Read a JSONL file. Any line that is not a valid record stops the run (no silent skips)."""
    records: list[FreeRecord] = []
    with path.open("r", encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, start=1):
            if not line.strip():
                continue
            try:
                raw = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"line {line_no}: not valid JSON ({exc.msg})") from exc
            if not isinstance(raw, dict):
                raise ValueError(f"line {line_no}: expected a JSON object")
            records.append(parse_record(raw, line_no))
    return records


def dedup_key(text: str) -> str:
    """Lowercase, no accents, letters and digits only, single spaces. Same key, same line."""
    decomposed = unicodedata.normalize("NFKD", text.lower())
    no_accents = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return " ".join(_NON_WORD_RE.sub(" ", no_accents).split())


def screen_record(record: FreeRecord, accepted_keys: set[str]) -> list[str]:
    """Issue codes for one record. Empty means accepted. ``accepted_keys`` is updated."""
    spec = {"setting": {"rooms": list(record.rooms)}}
    issues = check_reply(spec, {"max_words": record.max_words}, record.claim, record.answer)
    if issues:
        return issues
    key = dedup_key(record.answer)
    if key in accepted_keys:
        return [DUPLICATE_LINE]
    accepted_keys.add(key)
    return []


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _dump(obj: dict[str, Any]) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True) + "\n"


def run_screen(
    input_path: Path, out_dir: Path, marker: str = "SYNTHETIC", overwrite: bool = False
) -> dict[str, Any]:
    """Screen ``input_path`` and write the accepted, rejected and manifest files to ``out_dir``."""
    if marker not in ALLOWED_MARKERS:
        raise ValueError(f"marker must be one of {ALLOWED_MARKERS}, got {marker!r}")
    records = load_records(input_path)
    accepted_path = out_dir / f"{marker}_free_accepted.jsonl"
    rejected_path = out_dir / f"{marker}_free_rejected.jsonl"
    manifest_path = out_dir / f"{marker}_free_screen.manifest.json"
    if not overwrite and any(p.exists() for p in (accepted_path, rejected_path, manifest_path)):
        raise FileExistsError(f"{out_dir} already has screen outputs; pass --overwrite")
    out_dir.mkdir(parents=True, exist_ok=True)

    accepted_keys: set[str] = set()
    issue_counts: Counter[str] = Counter()
    accepted_lines: list[str] = []
    rejected_lines: list[str] = []
    for record in records:
        issues = screen_record(record, accepted_keys)
        if issues:
            issue_counts.update(issues)
            rejected_lines.append(_dump({**record.raw, "issues": issues}))
        else:
            accepted_lines.append(_dump(record.raw))

    accepted_path.write_text("".join(accepted_lines), encoding="utf-8")
    rejected_path.write_text("".join(rejected_lines), encoding="utf-8")
    manifest: dict[str, Any] = {
        "screen_version": SCREEN_VERSION,
        "marker": marker,
        "input": {
            "name": input_path.name,
            "sha256": sha256_of(input_path),
            "records": len(records),
        },
        "accepted": len(accepted_lines),
        "rejected": len(rejected_lines),
        "accepted_rate": round(len(accepted_lines) / len(records), 4) if records else None,
        "rejections_by_issue": {code: issue_counts[code] for code in RULES if issue_counts[code]},
        "cases": len({r.case_id for r in records}),
        "teachers": sorted({r.teacher for r in records}),
        "outputs": {"accepted": accepted_path.name, "rejected": rejected_path.name},
        "rules": list(RULES),
    }
    manifest_path.write_text(_dump(manifest), encoding="utf-8")
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("input", type=Path, help="JSONL of teacher answers (schema 0.1)")
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--marker", default="SYNTHETIC", choices=ALLOWED_MARKERS)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)
    try:
        manifest = run_screen(args.input, args.out_dir, args.marker, args.overwrite)
    except (ValueError, FileExistsError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(
        f"{manifest['input']['records']} records: {manifest['accepted']} accepted, "
        f"{manifest['rejected']} rejected -> {args.out_dir}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
