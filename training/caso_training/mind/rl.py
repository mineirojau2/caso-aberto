"""Offline reinforcement learning of the dialogue policy against simulated detectives.

Reward per episode (the policy controls the culprit's answers):
  - early_penalty if the detective convicts before `early_accuse_actions` actions ("caught too early");
  - impossible_penalty if the case can no longer be solved ("case made impossible");
  - a calibration term that pushes the detective win rate toward `target_win_rate`.
Learning uses REINFORCE with a batch-mean baseline and an entropy bonus.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import numpy as np
import numpy.typing as npt

from .config import MindConfig
from .game import FEATURE_DIM, Game, MemoryBank, Response
from .policy import Adam, PolicyNet, add_grads, zero_grads
from .stub_case import make_stub_case

CaseProvider = Callable[[int], dict[str, Any]]


@dataclass(frozen=True)
class TrainLog:
    step: int
    win_rate: float
    early_rate: float
    impossible_rate: float
    mean_reward: float


def episode_reward(
    win: bool, early: bool, impossible: bool, batch_win_rate: float, cfg: MindConfig
) -> float:
    """Reward of one episode for the policy (which controls the culprit's answers).

    The calibration term is directional and per episode. When the batch detective win rate is
    above the target, a detective win is penalized; when it is below, a detective win is rewarded.
    A batch-wide constant would cancel out in the baseline, so it cannot drive learning by itself.
    """
    direction = 1.0 if batch_win_rate > cfg.target_win_rate else -1.0
    calibration = -cfg.calibration_weight * direction * (float(win) - cfg.target_win_rate)
    return (
        -cfg.early_penalty * float(early) - cfg.impossible_penalty * float(impossible) + calibration
    )


def net_responder(
    net: PolicyNet, rng: np.random.Generator, sigma: float
) -> Callable[[npt.NDArray[np.float64]], Response]:
    def respond(features: npt.NDArray[np.float64]) -> Response:
        response, _ = net.sample(features, rng, sigma)
        return response

    return respond


def play(
    case_provider: CaseProvider,
    style: str,
    cfg: MindConfig,
    responder: Callable[[npt.NDArray[np.float64]], Response],
    rng: np.random.Generator,
    memory: MemoryBank,
    case_seed: int,
) -> Any:
    case = case_provider(case_seed)
    return Game(case, style, cfg, rng, memory).run(responder)


def train(
    cfg: MindConfig,
    seed: int,
    case_provider: CaseProvider = make_stub_case,
) -> tuple[PolicyNet, list[TrainLog]]:
    """Train a policy. Deterministic for a given (cfg, seed, case_provider)."""
    rng = np.random.default_rng(seed)
    net = PolicyNet(cfg.hidden_size, rng)
    opt = Adam(net.params, cfg.learning_rate)
    memory: MemoryBank = {}
    logs: list[TrainLog] = []
    for step in range(cfg.train_steps):
        results = []
        for _ in range(cfg.batch_size):
            style = cfg.styles[int(rng.integers(len(cfg.styles)))]
            ep_rng = np.random.default_rng(int(rng.integers(2**32)))
            responder = net_responder(net, ep_rng, cfg.intensity_sigma)
            results.append(play(case_provider, style, cfg, responder, ep_rng, memory, step))
        batch_win = float(np.mean([r.win for r in results]))
        rewards = np.array(
            [episode_reward(r.win, r.early, r.impossible, batch_win, cfg) for r in results]
        )
        baseline = float(rewards.mean())
        grads = zero_grads(net.params)
        for result, reward in zip(results, rewards, strict=True):
            adv = float(reward - baseline)
            for step_data in result.steps:
                info = step_data.response.sample
                if info is None:
                    continue
                part = net.log_prob_entropy_grads(step_data.features, info, adv, cfg.entropy_beta)
                add_grads(grads, part)
        scale = 1.0 / cfg.batch_size
        ascent = {k: g * scale for k, g in grads.items()}
        opt.step(net.params, ascent)
        logs.append(
            TrainLog(
                step=step,
                win_rate=batch_win,
                early_rate=float(np.mean([r.early for r in results])),
                impossible_rate=float(np.mean([r.impossible for r in results])),
                mean_reward=float(rewards.mean()),
            )
        )
    return net, logs


def feature_dim() -> int:
    return FEATURE_DIM
