"""Progress log and run control for the distillation loop (stdlib only).

The training run writes three things into its run folder, and the progress window only reads them:

- ``progress.jsonl``: one JSON line per event (``train`` per optimizer step, ``eval`` at start and
  at the end of each epoch, ``checkpoint`` when one is saved). Append-only.
- ``status.json``: the current state (``running``, ``paused``, ``stopped``, ``finished``), rewritten
  atomically, so a reader never sees half a file.
- control files: ``PAUSE`` makes the loop wait before the next step; ``STOP`` makes it save a
  checkpoint after the current step and exit. The window creates and removes these files.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

PROGRESS_FILE = "progress.jsonl"
STATUS_FILE = "status.json"
PAUSE_FILE = "PAUSE"
STOP_FILE = "STOP"


class EventLog:
    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, event: dict[str, Any]) -> None:
        record = {"ts": round(time.time(), 3), **event}
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
            fh.flush()


def write_status(out_dir: Path, **fields: Any) -> None:
    """Replace status.json in one step (write a temporary file, then rename)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / STATUS_FILE
    tmp = target.with_name(STATUS_FILE + ".tmp")
    payload = {"ts": round(time.time(), 3), **fields}
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, target)


def read_status(out_dir: Path) -> dict[str, Any] | None:
    path = out_dir / STATUS_FILE
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return None  # being replaced right now; the next refresh reads it


def control_requested(out_dir: Path) -> str | None:
    """'stop' wins over 'pause'; None means keep going."""
    if (out_dir / STOP_FILE).exists():
        return "stop"
    if (out_dir / PAUSE_FILE).exists():
        return "pause"
    return None


def read_events(path: Path) -> list[dict[str, Any]]:
    """All complete events. A last line cut off while being written is ignored, not an error."""
    if not path.is_file():
        return []
    events: list[dict[str, Any]] = []
    lines = path.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            events.append(json.loads(line))
        except ValueError:
            if i == len(lines) - 1:
                break
            raise
    return events


def summarize(events: list[dict[str, Any]], total_steps: int, window: int = 20) -> dict[str, Any]:
    """The numbers the window shows, computed from the events alone."""
    train = [e for e in events if e.get("type") == "train"]
    evals = [e for e in events if e.get("type") == "eval" and e.get("test_loss") is not None]
    checkpoints = [e for e in events if e.get("type") == "checkpoint"]
    last = train[-1] if train else None
    step = int(last["step"]) if last else 0
    rate = None
    if len(train) >= 2:
        recent = train[-window:]
        span = recent[-1]["ts"] - recent[0]["ts"]
        if span > 0:
            rate = (len(recent) - 1) / span  # steps per second over the recent window
    remaining = (total_steps - step) if total_steps else None
    eta = remaining / rate if rate and remaining is not None and remaining > 0 else None
    elapsed = (events[-1]["ts"] - events[0]["ts"]) if len(events) >= 2 else 0.0
    return {
        "step": step,
        "total_steps": total_steps,
        "percent": round(100.0 * step / total_steps, 2) if total_steps else None,
        "train_loss": last["loss"] if last else None,
        "train_points": [(int(e["step"]), float(e["loss"])) for e in train],
        "test_points": [(int(e["step"]), float(e["test_loss"])) for e in evals],
        "test_loss": evals[-1]["test_loss"] if evals else None,
        "elapsed_s": round(elapsed, 1),
        "eta_s": round(eta, 1) if eta is not None else None,
        "steps_per_s": round(rate, 4) if rate else None,
        "gpu_mem_gb": last.get("gpu_mem_gb") if last else None,
        "last_checkpoint": checkpoints[-1].get("path") if checkpoints else None,
    }
