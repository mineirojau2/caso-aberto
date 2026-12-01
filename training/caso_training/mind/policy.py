"""Compact dialogue policy: a small MLP in numpy with a manual REINFORCE gradient.

Input: the features of `game.Game.features` (FEATURE_DIM values).
Output: a DialogAct (`act`, 6 classes), an emotion label (6 classes) and an intensity drawn from
a Gaussian around a sigmoid mean. Pure numpy keeps the runtime small enough to port to a phone
(the exported JSON is pure weights and two activation functions).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt

from .game import ACTS, EMOTIONS, FEATURE_DIM, FEATURE_NAMES, Response

Vec = npt.NDArray[np.float64]
Mat = npt.NDArray[np.float64]
N_ACT = len(ACTS)
N_EMO = len(EMOTIONS)
N_OUT = N_ACT + N_EMO + 1  # act logits, emotion logits, intensity mean logit


@dataclass(frozen=True)
class PolicySample:
    act: int
    emo: int
    raw_intensity: float
    sigma: float


def _softmax(z: Vec) -> Vec:
    e = np.exp(z - z.max())
    return np.asarray(e / e.sum(), dtype=np.float64)


def _sigmoid(z: float) -> float:
    return float(1.0 / (1.0 + np.exp(-z)))


class PolicyNet:
    """Two tanh layers and one linear head. Parameters are plain numpy arrays."""

    def __init__(self, hidden: int, rng: np.random.Generator) -> None:
        self.params: dict[str, Any] = {
            "W1": rng.normal(0.0, np.sqrt(2.0 / FEATURE_DIM), (FEATURE_DIM, hidden)),
            "b1": np.zeros(hidden),
            "W2": rng.normal(0.0, np.sqrt(2.0 / hidden), (hidden, hidden)),
            "b2": np.zeros(hidden),
            "Wo": rng.normal(0.0, np.sqrt(1.0 / hidden), (hidden, N_OUT)) * 0.1,
            "bo": np.zeros(N_OUT),
        }

    def n_params(self) -> int:
        return int(sum(int(np.size(v)) for v in self.params.values()))

    def _forward_all(self, x: Vec) -> tuple[Vec, Vec, Vec]:
        """Hidden layer 1, hidden layer 2 and the raw output vector."""
        p = self.params
        h1 = np.tanh(x @ p["W1"] + p["b1"])
        h2 = np.tanh(h1 @ p["W2"] + p["b2"])
        out: Vec = h2 @ p["Wo"] + p["bo"]
        return h1, h2, out

    def distributions(self, x: Vec) -> tuple[Vec, Vec, float]:
        """Act probabilities, emotion probabilities and the intensity mean for features `x`."""
        _, _, out = self._forward_all(x)
        return (
            _softmax(out[:N_ACT]),
            _softmax(out[N_ACT : N_ACT + N_EMO]),
            _sigmoid(float(out[-1])),
        )

    def sample(
        self, x: Vec, rng: np.random.Generator, sigma: float
    ) -> tuple[Response, PolicySample]:
        pa, pe, mu = self.distributions(x)
        act = int(rng.choice(N_ACT, p=pa))
        emo = int(rng.choice(N_EMO, p=pe))
        raw = float(mu + sigma * rng.standard_normal())
        clipped = float(min(max(raw, 0.0), 1.0))
        info = PolicySample(act=act, emo=emo, raw_intensity=raw, sigma=sigma)
        return Response(ACTS[act], EMOTIONS[emo], clipped, sample=info), info

    def log_prob_entropy_grads(
        self, x: Vec, info: PolicySample, adv: float, beta: float
    ) -> dict[str, Any]:
        """Gradient of  adv * log pi(a|x) + beta * H(pi(.|x))  with respect to every parameter."""
        p = self.params
        h1, h2, out = self._forward_all(x)
        logits_a = out[:N_ACT]
        logits_e = out[N_ACT : N_ACT + N_EMO]
        z_mu = float(out[-1])
        pa = _softmax(logits_a)
        pe = _softmax(logits_e)
        mu = _sigmoid(z_mu)

        onehot_a = np.zeros(N_ACT)
        onehot_a[info.act] = 1.0
        onehot_e = np.zeros(N_EMO)
        onehot_e[info.emo] = 1.0
        ent_a = -float(np.sum(pa * np.log(pa + 1e-12)))
        ent_e = -float(np.sum(pe * np.log(pe + 1e-12)))
        d_a = adv * (onehot_a - pa) - beta * pa * (np.log(pa + 1e-12) + ent_a)
        d_e = adv * (onehot_e - pe) - beta * pe * (np.log(pe + 1e-12) + ent_e)
        s2 = info.sigma**2
        d_mu = adv * (info.raw_intensity - mu) / s2
        d_zmu = d_mu * mu * (1.0 - mu)

        d_out = np.concatenate([d_a, d_e, np.array([d_zmu])])
        grads: dict[str, Any] = {"Wo": np.outer(h2, d_out), "bo": d_out}
        d_h2 = p["Wo"] @ d_out
        d_z2 = d_h2 * (1.0 - h2**2)
        grads["W2"] = np.outer(h1, d_z2)
        grads["b2"] = d_z2
        d_h1 = p["W2"] @ d_z2
        d_z1 = d_h1 * (1.0 - h1**2)
        grads["W1"] = np.outer(x, d_z1)
        grads["b1"] = d_z1
        return grads

    def objective(self, x: Vec, info: PolicySample, adv: float, beta: float) -> float:
        """The scalar that `log_prob_entropy_grads` differentiates (used by tests)."""
        pa, pe, mu = self.distributions(x)
        logp = np.log(pa[info.act]) + np.log(pe[info.emo])
        logn = -0.5 * ((info.raw_intensity - mu) / info.sigma) ** 2
        ent_a = -float(np.sum(pa * np.log(pa + 1e-12)))
        ent_e = -float(np.sum(pe * np.log(pe + 1e-12)))
        return float(adv * (logp + logn) + beta * (ent_a + ent_e))

    def to_dict(self) -> dict[str, Any]:
        """Export for the device: weights only, with the input and output meanings."""
        return {
            "schema_version": "0.1",
            "kind": "mind_policy",
            "feature_names": list(FEATURE_NAMES),
            "acts": list(ACTS),
            "emotions": list(EMOTIONS),
            "hidden_size": int(self.params["b1"].shape[0]),
            "activation": "tanh",
            "intensity": "sigmoid(output[-1]) is the mean of a Gaussian; clip to [0, 1] for use",
            "weights": {k: np.asarray(v).tolist() for k, v in self.params.items()},
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PolicyNet:
        net = cls.__new__(cls)
        net.params = {k: np.asarray(v, dtype=np.float64) for k, v in data["weights"].items()}
        return net

    def save_json(self, path: Path) -> int:
        """Write the policy as JSON. Returns the file size in bytes."""
        text = json.dumps(self.to_dict(), ensure_ascii=False, separators=(",", ":"))
        path.write_text(text, encoding="utf-8")
        return path.stat().st_size

    @classmethod
    def load_json(cls, path: Path) -> PolicyNet:
        return cls.from_dict(json.loads(path.read_text(encoding="utf-8")))


class Adam:
    """Adam optimizer for gradient ascent on the parameters of a PolicyNet."""

    def __init__(
        self, params: dict[str, Any], lr: float, b1: float = 0.9, b2: float = 0.999
    ) -> None:
        self.lr = lr
        self.b1 = b1
        self.b2 = b2
        self.t = 0
        self.m = {k: np.zeros_like(v) for k, v in params.items()}
        self.v = {k: np.zeros_like(v) for k, v in params.items()}

    def step(self, params: dict[str, Any], grads: dict[str, Any]) -> None:
        self.t += 1
        eps = 1e-8
        for k, g in grads.items():
            self.m[k] = self.b1 * self.m[k] + (1 - self.b1) * g
            self.v[k] = self.b2 * self.v[k] + (1 - self.b2) * g * g
            m_hat = self.m[k] / (1 - self.b1**self.t)
            v_hat = self.v[k] / (1 - self.b2**self.t)
            params[k] = params[k] + self.lr * m_hat / (np.sqrt(v_hat) + eps)


def zero_grads(params: dict[str, Any]) -> dict[str, Any]:
    return {k: np.zeros_like(v) for k, v in params.items()}


def add_grads(total: dict[str, Any], part: dict[str, Any]) -> None:
    for k, g in part.items():
        total[k] += g
