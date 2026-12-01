"""Checksum manifest for an exported model file."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

MANIFEST_VERSION = "0.1"


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            digest.update(block)
    return digest.hexdigest()


def build_manifest(
    artefact: Path, source_model: str, source_revision: str, quantisation: str
) -> dict[str, Any]:
    return {
        "manifest_version": MANIFEST_VERSION,
        "artefact": artefact.name,
        "bytes": artefact.stat().st_size,
        "sha256": sha256_file(artefact),
        "source_model": source_model,
        "source_revision": source_revision,
        "quantisation": quantisation,
    }


def write_manifest(manifest: dict[str, Any], out: Path) -> None:
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
