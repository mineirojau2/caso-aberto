"""Offline reinforcement learning of the dialogue policy against simulated detectives.

Reward per episode (the policy controls the culprit's answers):
  - early_penalty if the detective convicts before `early_accuse_actions` actions ("caught too early");
  - impossible_penalty if the case can no longer be solved ("case made impossible");
  - a calibration term that pushes the detective win rate toward `target_win_rate`. The win rate
    is taken over the whole batch (calibration_scope "batch") or over the episodes of the same
    detective style (calibration_scope "style"), so each style is pushed toward the target.
Learning uses REINFORCE with a batch-mean baseline and an entropy bonus. Each episode draws its
case from the training pool of generated cases.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from .cases import PoolCase
from .config import MindConfig
from .game import EpisodeResult, Game, MemoryBank, Response
from .policy import Adam, PolicyNet, add_grads, zero_grads


@dataclass(frozen=True)
class TrainLog:
    step: int
    win_rate: float
    early_rate: float
    impossible_rate: float
    mean_reward: float


def episode_reward(
    win: bool, early: bool, impossible: bool, group_win_rate: float, cfg: MindConfig
) -> float:
    """Reward of one episode for the policy (which controls the culprit's answers).

    The calibration term is directional and per episode. When the detective win rate of the
    episode's group (the batch, or its style) is above the target, a detective win is penalized;
    when it is below, a detective win is rewarded. A constant would cancel out in the baseline.
    """
    direction = 1.0 if group_win_rate > cfg.target_win_rate else -1.0
    calibration = -cfg.calibration_weight * direction * (float(win) - cfg.target_win_rate)
    return (
        -cfg.early_penalty * float(early) - cfg.impossible_penalty * float(impossible) + calibration
    )


Bank = list[PolicyNet]


def as_bank(policy: PolicyNet | Bank) -> Bank:
    return policy if isinstance(policy, list) else [policy]


def head_index(bank: Bank, head: int) -> int:
    """A single-network bank always uses its only network; a head bank uses the estimated style."""
    return head if len(bank) > 1 else 0


def net_responder(
    policy: PolicyNet | Bank, rng: np.random.Generator, sigma: float
) -> Callable[..., Response]:
    bank = as_bank(policy)

    def respond(features: npt.NDArray[np.float64], head: int = 0) -> Response:
        net = bank[head_index(bank, head)]
        response, _ = net.sample(features, rng, sigma)
        return response

    return respond


def group_win_rates(results: list[EpisodeResult], scope: str) -> list[float]:
    """Win rate of the group each episode belongs to: the whole batch, or its style."""
    if scope == "batch":
        rate = float(np.mean([r.win for r in results]))
        return [rate] * len(results)
    by_style: dict[str, list[bool]] = {}
    for r in results:
        by_style.setdefault(r.style, []).append(r.win)
    means = {k: float(np.mean(v)) for k, v in by_style.items()}
    return [means[r.style] for r in results]


def train(cfg: MindConfig, seed: int, pool: list[PoolCase]) -> tuple[Bank, list[TrainLog]]:
    """Train the policy on cases drawn from `pool`. Deterministic for a given (cfg, seed, pool).

    Returns one network, or one network per configured style when `cfg.style_heads` is set. Each
    culprit answer is produced and learned by the head of the style the detective's history
    points to, so a head only learns from games its style estimate selects.
    """
    rng = np.random.default_rng(seed)
    n_heads = len(cfg.styles) if cfg.style_heads else 1
    bank: Bank = [PolicyNet(cfg.hidden_size, rng) for _ in range(n_heads)]
    opts = [Adam(net.params, cfg.learning_rate) for net in bank]
    memory: MemoryBank = {}
    logs: list[TrainLog] = []
    for step in range(cfg.train_steps):
        results: list[EpisodeResult] = []
        for _ in range(cfg.batch_size):
            style = cfg.styles[int(rng.integers(len(cfg.styles)))]
            case = pool[int(rng.integers(len(pool)))].spec
            ep_rng = np.random.default_rng(int(rng.integers(2**32)))
            responder = net_responder(bank, ep_rng, cfg.intensity_sigma)
            results.append(Game(case, style, cfg, ep_rng, memory).run(responder))
        groups = group_win_rates(results, cfg.calibration_scope)
        batch_win = float(np.mean([r.win for r in results]))
        rewards = np.array(
            [
                episode_reward(r.win, r.early, r.impossible, g, cfg)
                for r, g in zip(results, groups, strict=True)
            ]
        )
        baseline = float(rewards.mean())
        grads = [zero_grads(net.params) for net in bank]
        for result, reward in zip(results, rewards, strict=True):
            adv = float(reward - baseline)
            for step_data in result.steps:
                info = step_data.response.sample
                if info is None:
                    continue
                h = head_index(bank, step_data.head)
                part = bank[h].log_prob_entropy_grads(
                    step_data.features, info, adv, cfg.entropy_beta
                )
                add_grads(grads[h], part)
        scale = 1.0 / cfg.batch_size
        for h, net in enumerate(bank):
            ascent = {k: g * scale for k, g in grads[h].items()}
            opts[h].step(net.params, ascent)
        logs.append(
            TrainLog(
                step=step,
                win_rate=batch_win,
                early_rate=float(np.mean([r.early for r in results])),
                impossible_rate=float(np.mean([r.impossible for r in results])),
                mean_reward=float(rewards.mean()),
            )
        )
    return bank, logs
