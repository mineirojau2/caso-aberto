"""Pairs to supervised fine-tuning records (chat format, assistant = teacher line)."""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

SFT_VERSION = "0.1"


def to_sft_record(pair: dict[str, Any]) -> dict[str, Any]:
    """One accepted pair as a chat record. Rejected pairs have no target and are refused."""
    if not pair.get("accepted") or not pair.get("target"):
        raise ValueError(f"pair {pair.get('pair_id')} is not accepted; it has no target")
    messages = [{"role": m["role"], "content": m["content"]} for m in pair["messages"]]
    messages.append({"role": "assistant", "content": str(pair["target"])})
    return {"sft_version": SFT_VERSION, "pair_id": pair["pair_id"], "messages": messages}


def load_accepted(path: Path) -> Iterable[dict[str, Any]]:
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            pair = json.loads(line)
            if pair.get("accepted"):
                yield pair


def write_sft(pairs_path: Path, out: Path) -> int:
    count = 0
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as fh:
        for pair in load_accepted(pairs_path):
            fh.write(json.dumps(to_sft_record(pair), ensure_ascii=False) + "\n")
            count += 1
    return count
