"""The golden fixture for the on-device learner is reproducible and matches the committed file.

Floats are compared with a tolerance: the last digits of numpy's float results can differ between
numpy versions (CI pins 2.2.6, the development machine has a newer one), and the Kotlin parity
test uses the same 1e-9 tolerance.
"""

from __future__ import annotations

import json
from typing import Any

from caso_training.mind.device_fixture import DEFAULT_OUT, build_fixture

TOL = 1e-9


def assert_close(expected: Any, actual: Any, path: str = "$") -> None:
    if isinstance(expected, dict):
        assert isinstance(actual, dict), path
        assert expected.keys() == actual.keys(), path
        for key in expected:
            assert_close(expected[key], actual[key], f"{path}.{key}")
    elif isinstance(expected, list):
        assert isinstance(actual, list), path
        assert len(expected) == len(actual), path
        for i, (e, a) in enumerate(zip(expected, actual, strict=True)):
            assert_close(e, a, f"{path}[{i}]")
    elif isinstance(expected, float):
        assert abs(expected - actual) < TOL, f"{path}: {expected} vs {actual}"
    else:
        assert expected == actual, path


def test_committed_fixture_matches_the_generator() -> None:
    committed = json.loads(DEFAULT_OUT.read_text(encoding="utf-8"))
    assert_close(committed, json.loads(json.dumps(build_fixture())))
