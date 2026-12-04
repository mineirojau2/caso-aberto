"""The game's case document: format fields the Kotlin reader needs, marker, and parity with the bundled asset."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from caso_training.dialogue.export_case import MARKER, build_document

REPO = Path(__file__).resolve().parents[2]
GAME_ASSET = REPO / "game/android/app/src/main/assets/dialogue/case_seed3.json"
SAMPLE_ASSET = REPO / "engine/sample/src/main/assets/dialogue/case_seed3.json"


def test_marker_is_synthetic_not_sample() -> None:
    assert MARKER == "SYNTHETIC"
    assert build_document(3)["marker"] == "SYNTHETIC"


def test_document_has_the_fields_the_kotlin_reader_needs() -> None:
    doc = build_document(3)
    assert doc["schema_version"] == "0.1"
    spec = doc["spec"]
    for key in ("seed", "setting", "culprit", "characters", "timeline", "facts", "planned_lies"):
        assert key in spec, key
    assert set(spec["setting"]) >= {"place", "rooms"}
    assert all(set(c) >= {"id", "role", "secret", "motive"} for c in spec["characters"])
    assert all(set(f) >= {"id", "statement", "known_by"} for f in spec["facts"])
    assert len(doc["control_replies"]) == len(doc["questions"]) > 0


@pytest.mark.parametrize("asset", [GAME_ASSET, SAMPLE_ASSET])
def test_bundled_asset_matches_the_export(asset: Path) -> None:
    bundled = json.loads(asset.read_text(encoding="utf-8"))
    assert bundled == build_document(3)
