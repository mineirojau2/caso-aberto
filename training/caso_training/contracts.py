"""Validation of the v0.1 data contracts (CLAUDE.md section 6).

The JSON Schemas in ``/schemas`` are the source of truth. This module only loads
them and validates documents against them; it never defines fields on its own.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast

from jsonschema import Draft202012Validator

SCHEMAS_DIR = Path(__file__).resolve().parents[2] / "schemas"

_CONTRACT_FILES: dict[str, tuple[str, str | None]] = {
    "CaseSpec": ("case_spec.schema.json", None),
    "DialogAct": ("dialog_act.schema.json", None),
    "CharacterSheet": ("remaining.schema.json", "CharacterSheet"),
    "BeliefState": ("remaining.schema.json", "BeliefState"),
    "PolicyAction": ("remaining.schema.json", "PolicyAction"),
    "ProsodySpec": ("remaining.schema.json", "ProsodySpec"),
    "TurnRecord": ("remaining.schema.json", "TurnRecord"),
    "DeviceProfile": ("remaining.schema.json", "DeviceProfile"),
    "PerfSample": ("remaining.schema.json", "PerfSample"),
}


def contract_names() -> list[str]:
    """Return the names of every contract defined in ``/schemas``."""
    return sorted(_CONTRACT_FILES)


def load_schema(contract: str) -> dict[str, Any]:
    """Load the JSON Schema for one contract, resolving ``$defs`` entries."""
    if contract not in _CONTRACT_FILES:
        raise KeyError(f"unknown contract: {contract}")
    filename, def_name = _CONTRACT_FILES[contract]
    raw = json.loads((SCHEMAS_DIR / filename).read_text(encoding="utf-8"))
    if def_name is None:
        return cast(dict[str, Any], raw)
    # Keep $defs reachable so nested refs (none in v0.1) would still resolve.
    schema: dict[str, Any] = dict(raw["$defs"][def_name])
    schema["$defs"] = raw["$defs"]
    return schema


def validate(contract: str, document: dict[str, Any]) -> list[str]:
    """Validate ``document`` against ``contract``. Returns error messages (empty if valid)."""
    validator = Draft202012Validator(load_schema(contract))
    errors = sorted(validator.iter_errors(document), key=lambda e: list(e.path))
    return [f"{'/'.join(str(p) for p in e.path) or '<root>'}: {e.message}" for e in errors]
