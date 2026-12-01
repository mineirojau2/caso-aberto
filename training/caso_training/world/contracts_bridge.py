"""Schema check for CaseSpec, reusing the contract loader (no second copy of the schema)."""

from __future__ import annotations

from typing import Any

from caso_training.contracts import validate


def validate_spec(spec: dict[str, Any]) -> list[str]:
    """Return schema error messages for a CaseSpec (empty when valid)."""
    return validate("CaseSpec", spec)
