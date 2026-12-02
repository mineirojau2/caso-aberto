"""The golden fixture for the on-device learner is reproducible and matches the committed file."""

from __future__ import annotations

import json

from caso_training.mind.device_fixture import DEFAULT_OUT, build_fixture


def test_committed_fixture_matches_the_generator() -> None:
    committed = json.loads(DEFAULT_OUT.read_text(encoding="utf-8"))
    assert committed == json.loads(json.dumps(build_fixture()))
