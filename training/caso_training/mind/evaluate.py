"""Phase 6 evaluation: trains the policy, compares it with baselines and writes the reports.

Every output is SYNTHETIC: simulated detectives against a stub case. Files are prefixed
SYNTHETIC_SAMPLE_ because the case set is one stub case, not a generated set.

Run from training/:  python -m caso_training.mind.evaluate --config configs/mind_phase6.json
"""

from __future__ import annotations

import argparse
import csv
import math
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import numpy.typing as npt

from .baselines import fixed_omit, rule_based, uniform_random
from .config import MindConfig
from .game import EpisodeResult, Game, MemoryBank, Response
from .policy import PolicyNet
from .rl import TrainLog, net_responder, train
from .stub_case import make_stub_case

PREFIX = "SYNTHETIC_SAMPLE_"
DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / "configs" / "mind_phase6.json"
DEFAULT_OUT = Path(__file__).resolve().parents[2] / "reports"

Responder = Callable[[npt.NDArray[np.float64]], Response]


@dataclass(frozen=True)
class StyleSummary:
    policy: str
    style: str
    games: int
    win_rate: float
    win_se: float
    early_rate: float
    impossible_rate: float
    mean_actions: float
    tracker_top_accuracy: float
    tracker_precision: float
    tracker_recall: float


def _game_rng(cfg: MindConfig, style_idx: int, game_idx: int, salt: int) -> np.random.Generator:
    return np.random.default_rng([cfg.seed, salt, style_idx, game_idx])


def run_games(
    policy: str,
    responder_for: Callable[[np.random.Generator], Responder],
    style: str,
    style_idx: int,
    n: int,
    cfg: MindConfig,
    salt: int,
) -> list[EpisodeResult]:
    """Sequential games of one style. Memory carries over between them, like a returning player."""
    memory: MemoryBank = {}
    results: list[EpisodeResult] = []
    for k in range(n):
        rng = _game_rng(cfg, style_idx, k, salt)
        responder = responder_for(rng)
        results.append(Game(make_stub_case(), style, cfg, rng, memory).run(responder))
    return results


def summarize(policy: str, style: str, results: list[EpisodeResult]) -> StyleSummary:
    n = len(results)
    wins = np.array([r.win for r in results], dtype=float)
    p = float(wins.mean())
    se = math.sqrt(p * (1 - p) / n) if n else 0.0
    correct = [c for r in results for c in r.correct_by_turn]
    precisions: list[float] = []
    recalls: list[float] = []
    for r in results:
        known, truth = set(r.tracker_known), set(r.truth_known)
        inter = len(known & truth)
        precisions.append(inter / len(known) if known else 1.0)
        recalls.append(inter / len(truth) if truth else 1.0)
    return StyleSummary(
        policy=policy,
        style=style,
        games=n,
        win_rate=p,
        win_se=se,
        early_rate=float(np.mean([r.early for r in results])),
        impossible_rate=float(np.mean([r.impossible for r in results])),
        mean_actions=float(np.mean([r.actions_before_accusation for r in results])),
        tracker_top_accuracy=float(np.mean(correct)) if correct else 0.0,
        tracker_precision=float(np.mean(precisions)),
        tracker_recall=float(np.mean(recalls)),
    )


def adaptation_curve(
    responder_for: Callable[[np.random.Generator], Responder],
    style: str,
    style_idx: int,
    cfg: MindConfig,
    salt: int,
) -> list[float]:
    """Win rate per window of consecutive games for one returning player."""
    results = run_games("adapt", responder_for, style, style_idx, cfg.adaptation_games, cfg, salt)
    wins = [float(r.win) for r in results]
    w = cfg.adaptation_window
    return [float(np.mean(wins[i : i + w])) for i in range(0, len(wins) - w + 1, w)]


def games_to_target(curve: list[float], cfg: MindConfig) -> int | None:
    """Index (in games, end of window) of the first window within tolerance of the target."""
    for i, wr in enumerate(curve):
        if abs(wr - cfg.target_win_rate) <= cfg.adaptation_tolerance:
            return (i + 1) * cfg.adaptation_window
    return None


def _write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _fmt(x: float) -> str:
    return f"{x:.3f}"


def run_all(cfg: MindConfig, out: Path) -> str:
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    learned, train_logs = train(cfg, cfg.seed)
    no_mem_cfg = MindConfig(**{**cfg.__dict__, "use_memory": False})
    learned_nm, train_logs_nm = train(no_mem_cfg, cfg.seed)
    train_seconds = time.perf_counter() - t0

    def learned_for(net: PolicyNet) -> Callable[[np.random.Generator], Responder]:
        return lambda rng: net_responder(net, rng, cfg.intensity_sigma)

    policies: dict[str, Callable[[np.random.Generator], Responder]] = {
        "fixed_omit": lambda rng: fixed_omit,
        "rule_based": lambda rng: rule_based,
        "uniform_random": lambda rng: uniform_random(rng),
        "learned": learned_for(learned),
        "learned_no_memory": learned_for(learned_nm),
    }

    summaries: list[StyleSummary] = []
    for name, factory in policies.items():
        for idx, style in enumerate(cfg.styles):
            res = run_games(name, factory, style, idx, cfg.eval_games_per_style, cfg, salt=1)
            summaries.append(summarize(name, style, res))

    adaptation: list[dict[str, object]] = []
    for name, factory in (
        ("learned", learned_for(learned)),
        ("learned_no_memory", learned_for(learned_nm)),
    ):
        for idx, style in enumerate(cfg.styles):
            curve = adaptation_curve(factory, style, idx, cfg, salt=2)
            adaptation.append(
                {
                    "policy": name,
                    "style": style,
                    "window_games": cfg.adaptation_window,
                    "win_rate_by_window": " ".join(_fmt(x) for x in curve),
                    "first_window_win_rate": _fmt(curve[0]),
                    "last_window_win_rate": _fmt(curve[-1]),
                    "games_to_target": games_to_target(curve, cfg) or "not_reached",
                }
            )

    policy_path = out / f"{PREFIX}policy_v0.1.json"
    size = learned.save_json(policy_path)
    _write_csv(
        out / f"{PREFIX}phase6_eval.csv",
        [s.__dict__ for s in summaries],
    )
    _write_csv(out / f"{PREFIX}phase6_adaptation.csv", adaptation)
    training_rows: list[dict[str, object]] = []
    for name, logs in (("learned", train_logs), ("learned_no_memory", train_logs_nm)):
        for log in logs:
            row: dict[str, object] = {"policy": name}
            row.update(log.__dict__)
            training_rows.append(row)
    _write_csv(out / f"{PREFIX}phase6_training.csv", training_rows)

    report = render_report(cfg, summaries, adaptation, train_logs, train_seconds, learned, size)
    (out / f"{PREFIX}phase6_report.md").write_text(report, encoding="utf-8")
    return report


def render_report(
    cfg: MindConfig,
    summaries: list[StyleSummary],
    adaptation: list[dict[str, object]],
    train_logs: list[TrainLog],
    train_seconds: float,
    net: PolicyNet,
    policy_bytes: int,
) -> str:
    lines: list[str] = []
    lines.append("# SYNTHETIC_SAMPLE: Phase 6 results (simulated detectives, stub case)")
    lines.append("")
    lines.append(
        "All numbers come from a real run of `caso_training.mind.evaluate` with fixed seeds. "
        "They are simulated games on one stub case, not player data, and the case set is too "
        "small to generalize. Win rate standard error is shown after each rate."
    )
    lines.append("")
    lines.append(f"- Seed: {cfg.seed}; training steps: {cfg.train_steps}; batch: {cfg.batch_size}")
    lines.append(f"- Games per style per policy: {cfg.eval_games_per_style}")
    lines.append(f"- Target detective win rate: {cfg.target_win_rate}")
    lines.append(f"- Policy parameters: {net.n_params()}; JSON size: {policy_bytes} bytes")
    lines.append(
        f"- Training wall time for both learned policies: {train_seconds:.1f} s (container CPU)"
    )
    lines.append("")
    lines.append("## Win rate by policy and detective style")
    lines.append("")
    styles = list(cfg.styles)
    lines.append("| policy | " + " | ".join(styles) + " | mean |")
    lines.append("|---|" + "---|" * (len(styles) + 1))
    for policy in dict.fromkeys(s.policy for s in summaries):
        by_style = {s.style: s for s in summaries if s.policy == policy}
        cells = [f"{_fmt(by_style[st].win_rate)} ±{_fmt(by_style[st].win_se)}" for st in styles]
        mean = float(np.mean([by_style[st].win_rate for st in styles]))
        lines.append(f"| {policy} | " + " | ".join(cells) + f" | {_fmt(mean)} |")
    lines.append("")
    lines.append("## Caught too early, case made impossible, tracker accuracy (learned policy)")
    lines.append("")
    lines.append(
        "| style | early win | impossible | actions before accusation | tracker top suspect correct | "
        "tracker known-fact precision | tracker known-fact recall |"
    )
    lines.append("|---|---|---|---|---|---|---|")
    for s in summaries:
        if s.policy != "learned":
            continue
        lines.append(
            f"| {s.style} | {_fmt(s.early_rate)} | {_fmt(s.impossible_rate)} | "
            f"{s.mean_actions:.2f} | {_fmt(s.tracker_top_accuracy)} | "
            f"{_fmt(s.tracker_precision)} | {_fmt(s.tracker_recall)} |"
        )
    lines.append("")
    lines.append("## Adaptation to each detective style (returning player, windows of games)")
    lines.append("")
    lines.append("| policy | style | first window | last window | games to target (±tolerance) |")
    lines.append("|---|---|---|---|---|")
    for row in adaptation:
        lines.append(
            f"| {row['policy']} | {row['style']} | {row['first_window_win_rate']} | "
            f"{row['last_window_win_rate']} | {row['games_to_target']} |"
        )
    lines.append("")
    lines.append("## Training curve (learned policy, every 50 steps)")
    lines.append("")
    lines.append("| step | batch win rate | early rate | impossible rate | mean reward |")
    lines.append("|---|---|---|---|---|")
    for log in train_logs[::50] + [train_logs[-1]]:
        lines.append(
            f"| {log.step} | {_fmt(log.win_rate)} | {_fmt(log.early_rate)} | "
            f"{_fmt(log.impossible_rate)} | {log.mean_reward:.3f} |"
        )
    lines.append("")
    lines.append(
        "Raw data: `*_phase6_eval.csv`, `*_phase6_adaptation.csv`, `*_phase6_training.csv`."
    )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    cfg = MindConfig.from_json(args.config)
    report = run_all(cfg, args.out)
    print(report)


if __name__ == "__main__":
    main()
