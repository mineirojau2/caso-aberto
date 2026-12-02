"""Writes the golden fixture that checks the on-device learner (engine/mind-learner) against numpy.

The Kotlin learner must reproduce, to 1e-9, the forward pass, the objective and the gradients of
`policy.PolicyNet`. This script builds a small seeded network, evaluates it on fixed inputs and
writes the weights plus the expected values to `engine/mind-learner/src/test/resources/`.

Run from `training/`:  python -m caso_training.mind.device_fixture
The output is deterministic: the test `tests/test_device_fixture.py` regenerates it and compares.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from .game import FEATURE_DIM
from .policy import PolicyNet

FIXTURE_SEED = 20261202
FIXTURE_HIDDEN = 8
FIXTURE_SIGMA = 0.15
FIXTURE_ENTROPY_BETA = 0.01
FIXTURE_ADV = 0.7
FIXTURE_CASES = 3

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUT = (
    REPO_ROOT / "engine" / "mind-learner" / "src" / "test" / "resources" / "policy_fixture.json"
)


def build_fixture() -> dict[str, Any]:
    rng = np.random.default_rng(FIXTURE_SEED)
    net = PolicyNet(FIXTURE_HIDDEN, rng)
    cases: list[dict[str, Any]] = []
    for _ in range(FIXTURE_CASES):
        x = rng.uniform(0.0, 1.0, FEATURE_DIM)
        act = int(rng.integers(6))
        emo = int(rng.integers(6))
        raw = float(rng.uniform(0.0, 1.0))
        pa, pe, mu = net.distributions(x)
        from .policy import PolicySample

        info = PolicySample(act=act, emo=emo, raw_intensity=raw, sigma=FIXTURE_SIGMA)
        grads = net.log_prob_entropy_grads(x, info, FIXTURE_ADV, FIXTURE_ENTROPY_BETA)
        cases.append(
            {
                "x": x.tolist(),
                "act": act,
                "emo": emo,
                "raw_intensity": raw,
                "sigma": FIXTURE_SIGMA,
                "adv": FIXTURE_ADV,
                "beta": FIXTURE_ENTROPY_BETA,
                "p_act": pa.tolist(),
                "p_emo": pe.tolist(),
                "mu": mu,
                "objective": net.objective(x, info, FIXTURE_ADV, FIXTURE_ENTROPY_BETA),
                "grads": {k: np.asarray(v).tolist() for k, v in grads.items()},
            }
        )
    return {
        "schema_version": "0.1",
        "kind": "mind_policy_fixture",
        "generator": "caso_training.mind.device_fixture",
        "seed": FIXTURE_SEED,
        "policy": net.to_dict(),
        "cases": cases,
    }


def write_fixture(path: Path = DEFAULT_OUT) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(build_fixture(), ensure_ascii=False, indent=1)
    path.write_text(text + "\n", encoding="utf-8")
    return path


if __name__ == "__main__":
    print(write_fixture())
