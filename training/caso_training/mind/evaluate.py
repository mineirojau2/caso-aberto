"""Phase 6 evaluation on generated cases: trains the policy, compares it with baselines, writes reports.

Cases come from the Phase 3 generator (verified, bucketed by case type and difficulty). Training
uses the train pool. Evaluation uses the validation pool (for choosing settings) or the test pool
(for the reported numbers). Every output is SYNTHETIC: simulated detectives, generated cases.
Files are prefixed SYNTHETIC_SAMPLE_ because the pools are small (CLAUDE.md rule 1).

Run from training/:  python -m caso_training.mind.evaluate --split test
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import numpy.typing as npt

from .baselines import fixed_omit, rule_based, uniform_random
from .cases import LEVELS, TEMPLATES, PoolCase, build_pool
from .config import MindConfig
from .game import EpisodeResult, Game, MemoryBank, Response
from .rl import Bank, TrainLog, net_responder, train

PREFIX = "SYNTHETIC_SAMPLE_phase6gen_"
DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / "configs" / "mind_phase6_gen.json"
DEFAULT_OUT = Path(__file__).resolve().parents[2] / "reports"

Responder = Callable[..., Response]
ResponderFor = Callable[[np.random.Generator], Responder]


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


@dataclass(frozen=True)
class Played:
    """One evaluated game with the bucket of the case it was played on."""

    case: PoolCase
    result: EpisodeResult


def _game_rng(cfg: MindConfig, style_idx: int, game_idx: int, salt: int) -> np.random.Generator:
    return np.random.default_rng([cfg.seed, salt, style_idx, game_idx])


def run_games(
    responder_for: ResponderFor,
    style: str,
    style_idx: int,
    cases: list[PoolCase],
    cfg: MindConfig,
    salt: int,
) -> list[Played]:
    """One style plays `cases` in order. Memory carries over, like a returning player."""
    memory: MemoryBank = {}
    played: list[Played] = []
    for k, pc in enumerate(cases):
        rng = _game_rng(cfg, style_idx, k, salt)
        result = Game(pc.spec, style, cfg, rng, memory).run(responder_for(rng))
        played.append(Played(pc, result))
    return played


def _order(pool: list[PoolCase], cfg: MindConfig, style_idx: int, salt: int) -> list[PoolCase]:
    """A fixed, style-specific shuffle of the pool, so styles do not all meet the same order."""
    rng = np.random.default_rng([cfg.seed, salt, style_idx, 999])
    return [pool[i] for i in rng.permutation(len(pool))]


def summarize(policy: str, style: str, played: list[Played]) -> StyleSummary:
    results = [p.result for p in played]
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
    responder_for: ResponderFor,
    style: str,
    style_idx: int,
    pool: list[PoolCase],
    cfg: MindConfig,
    salt: int,
) -> list[float]:
    """Win rate per window of consecutive games for one returning player."""
    order = _order(pool, cfg, style_idx, salt)
    cases = [order[k % len(order)] for k in range(cfg.adaptation_games)]
    played = run_games(responder_for, style, style_idx, cases, cfg, salt)
    wins = [float(p.result.win) for p in played]
    w = cfg.adaptation_window
    return [float(np.mean(wins[i : i + w])) for i in range(0, len(wins) - w + 1, w)]


def games_to_target(curve: list[float], cfg: MindConfig) -> int | None:
    """Games played (end of window) when the first window is within tolerance of the target."""
    for i, wr in enumerate(curve):
        if abs(wr - cfg.target_win_rate) <= cfg.adaptation_tolerance:
            return (i + 1) * cfg.adaptation_window
    return None


def _save_bank(bank: Bank, styles: tuple[str, ...], path: Path) -> int:
    """One network is written as in PolicyNet.save_json; a head bank as one JSON with a head per style."""
    if len(bank) == 1:
        return bank[0].save_json(path)
    payload = {
        "schema_version": "0.2",
        "kind": "mind_policy_heads",
        "style_order": list(styles),
        "heads": [net.to_dict() for net in bank],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), "utf-8")
    return path.stat().st_size


def _write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _fmt(x: float) -> str:
    return f"{x:.3f}"


def bucket_rates(played: list[Played]) -> dict[tuple[str, str], float]:
    """Detective win rate per (template, level), pooled over the styles in `played`."""
    rates: dict[tuple[str, str], float] = {}
    for t in TEMPLATES:
        for lv in LEVELS:
            wins = [p.result.win for p in played if p.case.template == t and p.case.level == lv]
            rates[(t, lv)] = float(np.mean(wins)) if wins else float("nan")
    return rates


def run_all(cfg: MindConfig, split: str, out: Path) -> str:
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    train_pool = build_pool(cfg.train_seed_start, cfg.train_cases_per_bucket)
    if split == "test":
        eval_pool = build_pool(cfg.test_seed_start, cfg.test_cases_per_bucket)
    else:
        eval_pool = build_pool(cfg.val_seed_start, cfg.val_cases_per_bucket)
    learned, train_logs = train(cfg, cfg.seed, train_pool)
    no_mem_cfg = MindConfig(**{**cfg.__dict__, "use_memory": False})
    learned_nm, train_logs_nm = train(no_mem_cfg, cfg.seed, train_pool)
    train_seconds = time.perf_counter() - t0

    def learned_for(bank: Bank) -> ResponderFor:
        return lambda rng: net_responder(bank, rng, cfg.intensity_sigma)

    policies: dict[str, ResponderFor] = {
        "fixed_omit": lambda rng: fixed_omit,
        "rule_based": lambda rng: rule_based,
        "uniform_random": lambda rng: uniform_random(rng),
        "learned": learned_for(learned),
        "learned_no_memory": learned_for(learned_nm),
    }

    summaries: list[StyleSummary] = []
    by_policy: dict[str, list[Played]] = {}
    for name, factory in policies.items():
        by_policy[name] = []
        for idx, style in enumerate(cfg.styles):
            cases = _order(eval_pool, cfg, idx, salt=1)
            played = run_games(factory, style, idx, cases, cfg, salt=1)
            by_policy[name].extend(played)
            summaries.append(summarize(name, style, played))

    adaptation: list[dict[str, object]] = []
    for name, factory in (
        ("learned", learned_for(learned)),
        ("learned_no_memory", learned_for(learned_nm)),
    ):
        for idx, style in enumerate(cfg.styles):
            curve = adaptation_curve(factory, style, idx, eval_pool, cfg, salt=2)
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

    tag = f"{PREFIX}{split}_"
    policy_path = out / f"{tag}policy.json"
    size = _save_bank(learned, cfg.styles, policy_path)
    _write_csv(out / f"{tag}eval.csv", [s.__dict__ for s in summaries])
    _write_csv(out / f"{tag}adaptation.csv", adaptation)
    training_rows: list[dict[str, object]] = []
    for name, logs in (("learned", train_logs), ("learned_no_memory", train_logs_nm)):
        for log in logs:
            row: dict[str, object] = {"policy": name}
            row.update(log.__dict__)
            training_rows.append(row)
    _write_csv(out / f"{tag}training.csv", training_rows)

    report = render_report(
        cfg, split, eval_pool, train_pool, summaries, by_policy, adaptation, train_logs,
        train_seconds, learned, size,
    )  # fmt: skip
    (out / f"{tag}report.md").write_text(report, encoding="utf-8")
    return report


def render_report(
    cfg: MindConfig,
    split: str,
    eval_pool: list[PoolCase],
    train_pool: list[PoolCase],
    summaries: list[StyleSummary],
    by_policy: dict[str, list[Played]],
    adaptation: list[dict[str, object]],
    train_logs: list[TrainLog],
    train_seconds: float,
    net: Bank,
    policy_bytes: int,
) -> str:
    lines: list[str] = []
    lines.append(f"# SYNTHETIC_SAMPLE: Phase 6 on generated cases ({split} pool)")
    lines.append("")
    lines.append(
        "All numbers come from a real run of `caso_training.mind.evaluate` with fixed seeds. "
        "The games are simulated detectives against cases from the Phase 3 generator, not player "
        "data. The pools are small (see below), so the results are a sample. Standard error is "
        "shown after each win rate."
    )
    lines.append("")
    lines.append(f"- Split: {split} (train pool is always the training split)")
    lines.append(
        f"- Cases: {len(eval_pool)} evaluation cases, {len(train_pool)} training cases; "
        f"each style plays every evaluation case once per policy"
    )
    lines.append(
        f"- Seed: {cfg.seed}; training steps: {cfg.train_steps}; batch: {cfg.batch_size}; "
        f"calibration scope: {cfg.calibration_scope}"
    )
    lines.append(f"- Target detective win rate: {cfg.target_win_rate}")
    lines.append(
        f"- Policy parameters: {sum(n.n_params() for n in net)} in {len(net)} network(s); "
        f"JSON size: {policy_bytes} bytes"
    )
    lines.append(f"- Training and evaluation wall time: {train_seconds:.1f} s (container CPU)")
    lines.append("")
    styles = list(cfg.styles)
    lines.append("## Win rate by policy and detective style (target 0.5)")
    lines.append("")
    lines.append("| policy | " + " | ".join(styles) + " | mean | spread (max-min) |")
    lines.append("|---|" + "---|" * (len(styles) + 2))
    for policy in dict.fromkeys(s.policy for s in summaries):
        by_style = {s.style: s for s in summaries if s.policy == policy}
        cells = [f"{_fmt(by_style[st].win_rate)} ±{_fmt(by_style[st].win_se)}" for st in styles]
        rates = [by_style[st].win_rate for st in styles]
        lines.append(
            f"| {policy} | " + " | ".join(cells)
            + f" | {_fmt(float(np.mean(rates)))} | {_fmt(max(rates) - min(rates))} |"
        )  # fmt: skip
    lines.append("")
    lines.append("## Win rate by case type and difficulty (mean over the five styles)")
    lines.append("")
    policies = list(dict.fromkeys(s.policy for s in summaries))
    lines.append("| case type | level | " + " | ".join(policies) + " |")
    lines.append("|---|---|" + "---|" * len(policies))
    rates_by_policy = {p: bucket_rates(by_policy[p]) for p in policies}
    for t in TEMPLATES:
        for lv in LEVELS:
            cells = [_fmt(rates_by_policy[p][(t, lv)]) for p in policies]
            lines.append(f"| {t} | {lv} | " + " | ".join(cells) + " |")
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
    lines.append(f"Raw data: `{PREFIX}{split}_eval.csv`, `_adaptation.csv`, `_training.csv`.")
    lines.append("")
    lines.append("")
    lines.append("## Style estimator (learned policy, end of each game)")
    lines.append("")
    lines.append("| style | games | estimate correct |")
    lines.append("|---|---|---|")
    learned_played = by_policy.get("learned", [])
    for style in cfg.styles:
        mine = [p.result for p in learned_played if p.result.style == style]
        rate = float(np.mean([r.est_correct for r in mine])) if mine else float("nan")
        lines.append(f"| {style} | {len(mine)} | {_fmt(rate)} |")
    all_rate = (
        float(np.mean([p.result.est_correct for p in learned_played])) if learned_played else 0.0
    )
    lines.append(f"| all | {len(learned_played)} | {_fmt(all_rate)} |")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--split", choices=("val", "test"), default="test")
    args = parser.parse_args()
    cfg = MindConfig.from_json(args.config)
    report = run_all(cfg, args.split, args.out)
    print(report)


if __name__ == "__main__":
    main()
