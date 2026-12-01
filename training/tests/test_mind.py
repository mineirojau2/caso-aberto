"""Tests for the Phase 6 mind package: tracker, game, policy, RL loop, case pools and configuration."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pytest

from caso_training.contracts import validate
from caso_training.mind.baselines import fixed_omit, rule_based
from caso_training.mind.belief import BeliefTracker, Observation
from caso_training.mind.cases import (
    LEVELS,
    TEMPLATES,
    PoolCase,
    build_pool,
    crime_fact_id,
    difficulty_score,
    level_of,
)
from caso_training.mind.config import MindConfig
from caso_training.mind.detectives import STYLES
from caso_training.mind.evaluate import Played, summarize
from caso_training.mind.game import ACTS, FEATURE_DIM, EpisodeResult, Game, Response
from caso_training.mind.policy import Adam, PolicyNet, add_grads, zero_grads
from caso_training.mind.rl import episode_reward, group_win_rates, train
from caso_training.world.verifier import verify

CONFIG_PATH = Path(__file__).resolve().parents[1] / "configs" / "mind_phase6_gen.json"
CFG = MindConfig()
POOL: list[PoolCase] = build_pool(0, 1)  # one verified case per (type, level)


def _case(i: int = 0) -> dict[str, Any]:
    return POOL[i].spec


def _game(style: str = "metodico", seed: int = 0, case_index: int = 0) -> Game:
    return Game(_case(case_index), style, CFG, np.random.default_rng(seed), {})


def _fixed(act: str, intensity: float = 0.2, emotion: str = "neutral") -> Response:
    return Response(act, emotion, intensity)


def _culprit_presence_fact(case: dict[str, Any]) -> str:
    return next(f["id"] for f in case["facts"] if f["id"].startswith(f"at:{case['culprit']}:"))


# ------------------------------------------------------------------ case pools


def test_pool_has_the_requested_number_of_verified_cases_per_bucket() -> None:
    pool = build_pool(0, 2)
    assert len(pool) == len(TEMPLATES) * len(LEVELS) * 2
    for pc in pool:
        assert verify(pc.spec).ok
        assert level_of(pc.spec) == pc.level
        assert pc.spec["template"] == pc.template


def test_pool_is_deterministic_for_a_seed_range() -> None:
    a = [pc.seed for pc in build_pool(500, 2)]
    b = [pc.seed for pc in build_pool(500, 2)]
    assert a == b


def test_difficulty_score_counts_suspects_false_clues_and_lies() -> None:
    case = _case()
    false_clues = sum(1 for c in case["clues"] if c["id"].startswith("clue:false:"))
    expected = len(case["characters"]) - 3 + false_clues + len(case["planned_lies"]) - 1
    assert difficulty_score(case) == expected


def test_crime_fact_is_the_crime_on_the_solution_path() -> None:
    for i in range(len(POOL)):
        case = _case(i)
        fact = crime_fact_id(case)
        assert fact.startswith("crime:")
        assert fact in case["solution_path"]


# ------------------------------------------------------------------ config


def test_default_config_file_loads() -> None:
    cfg = MindConfig.from_json(CONFIG_PATH)
    assert cfg.styles == ("metodico", "agressivo", "aleatorio", "focado_horarios", "focado_motivos")
    assert cfg.test_seed_start > cfg.val_seed_start > cfg.train_seed_start


def test_unknown_config_key_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text('{"target_win_rat": 0.5}', encoding="utf-8")
    with pytest.raises(ValueError, match="unknown config keys"):
        MindConfig.from_json(path)


def test_bad_calibration_scope_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text('{"calibration_scope": "world"}', encoding="utf-8")
    with pytest.raises(ValueError, match="calibration_scope"):
        MindConfig.from_json(path)


# ------------------------------------------------------------------ tracker


def test_mention_is_a_whole_word_match() -> None:
    case = {
        "facts": [
            {"id": "at:celia:hall@21:00", "statement": "celia estava em hall às 21:00"},
        ]
    }
    tracker = BeliefTracker(case, ["celia", "lia"])
    before = tracker.suspicion("lia")
    tracker.update(Observation(new_facts=("at:celia:hall@21:00",)))
    assert tracker.suspicion("celia") > 0.12
    assert tracker.suspicion("lia") == pytest.approx(before)


def test_tracker_learns_facts_and_suspects_mentioned_character() -> None:
    case = _case()
    chars = [c["id"] for c in case["characters"]]
    tracker = BeliefTracker(case, chars)
    fact = _culprit_presence_fact(case)
    tracker.update(Observation(new_facts=(fact,)))
    assert tracker.known_facts == [fact]
    assert tracker.suspicion(case["culprit"]) > tracker.suspicion(
        next(c for c in chars if c != case["culprit"])
    )
    assert tracker.top_suspect() == case["culprit"]


def test_contradiction_raises_suspicion_of_the_speaker() -> None:
    case = _case()
    chars = [c["id"] for c in case["characters"]]
    culprit = case["culprit"]
    base = BeliefTracker(case, chars)
    contra = BeliefTracker(case, chars)
    base.update(Observation(target=culprit, act="deny"))
    contra.update(Observation(target=culprit, act="deny", contradicted=True))
    assert contra.suspicion(culprit) > base.suspicion(culprit)


def test_belief_state_matches_contract() -> None:
    case = _case()
    chars = [c["id"] for c in case["characters"]]
    tracker = BeliefTracker(case, chars)
    tracker.update(Observation(new_facts=(_culprit_presence_fact(case),)))
    assert validate("BeliefState", tracker.to_belief_state(chars[0])) == []


def test_tracker_accuracy_on_simulated_games_with_known_truth() -> None:
    """Accuracy test on generated cases: the tracker's view is compared with the simulated truth.

    Thresholds are regression floors, not targets. On generated cases the tracker's top suspect
    is correct only about 0.3 of the time for a passive policy (measured in the generated-case
    report): the tracker sees less than the stub case allowed, which is a finding, not a pass.
    """
    pool = build_pool(0, 2)
    results = []
    for k, pc in enumerate(pool):
        for style in CFG.styles:
            rng = np.random.default_rng([CFG.seed, 7, k, CFG.styles.index(style)])
            results.append(Game(pc.spec, style, CFG, rng, {}).run(fixed_omit))
    correct = [c for r in results for c in r.correct_by_turn[2:]]
    top_acc = float(np.mean(correct))
    precisions = []
    recalls = []
    for r in results:
        known, truth = set(r.tracker_known), set(r.truth_known)
        inter = len(known & truth)
        precisions.append(inter / len(known) if known else 1.0)
        recalls.append(inter / len(truth) if truth else 1.0)
    assert top_acc >= 0.25
    assert float(np.mean(precisions)) >= 0.85
    assert float(np.mean(recalls)) >= 0.99


# ------------------------------------------------------------------- game


def test_same_seed_gives_same_episode() -> None:
    a = _game("aleatorio", seed=3).run(rule_based)
    b = _game("aleatorio", seed=3).run(rule_based)
    assert a.accused == b.accused and a.win == b.win
    assert a.correct_by_turn == b.correct_by_turn


def test_culprit_reveal_on_crime_teaches_the_detective_the_crime() -> None:
    game = _game()
    steps: list[object] = []
    game._ask(game.culprit, "crime", lambda f, h=0: _fixed("reveal"), steps)  # type: ignore[arg-type]
    assert game.crime in game.learned
    assert game.crime in game.tracker.known_facts


def test_deny_is_contradicted_once_the_crime_is_known() -> None:
    game = _game()
    game.learned.add(game.crime)
    before = game.tracker.suspicion(game.culprit)
    game._ask(game.culprit, "crime", lambda f, h=0: _fixed("deny"), [])  # type: ignore[arg-type]
    assert game.tracker.suspicion(game.culprit) - before > 0.3


def test_strong_anger_silences_witnesses_and_destroys_crime_clues() -> None:
    game = _game()
    game._ask(game.culprit, "other", lambda f, h=0: _fixed("get_angry", 0.95, "angry"), [])  # type: ignore[arg-type]
    assert game.witnesses_silenced
    assert not game._crime_clue_alive()
    assert game._is_impossible()


def test_deflection_raises_suspicion_of_a_scapegoat() -> None:
    game = _game()
    scapegoat = game._scapegoat()
    assert scapegoat != game.culprit
    before = game.tracker.suspicion(scapegoat)
    game._ask(game.culprit, "crime", lambda f, h=0: _fixed("deflect", 0.5, "nervous"), [])  # type: ignore[arg-type]
    assert game.tracker.suspicion(scapegoat) > before


def test_features_have_expected_shape_and_range() -> None:
    game = _game()
    x = game.features("crime")
    assert x.shape == (FEATURE_DIM,)
    assert np.all(x >= 0.0) and np.all(x <= 1.0)


@pytest.mark.parametrize("style", sorted(STYLES))
@pytest.mark.parametrize("case_index", range(0, 9, 4))
def test_every_style_finishes_an_episode(style: str, case_index: int) -> None:
    result = _game(style, seed=11, case_index=case_index).run(rule_based)
    names = {c["id"] for c in _case(case_index)["characters"]}
    assert result.accused in names
    assert 0 <= result.actions_before_accusation <= CFG.max_turns


def test_memory_is_updated_per_style() -> None:
    memory: dict[str, np.ndarray] = {}
    Game(_case(), "agressivo", CFG, np.random.default_rng(0), memory).run(rule_based)
    assert "agressivo" in memory and memory["agressivo"].shape == (3,)


# ------------------------------------------------------------------ policy


def test_policy_distributions_are_valid() -> None:
    net = PolicyNet(16, np.random.default_rng(0))
    pa, pe, mu = net.distributions(np.linspace(0, 1, FEATURE_DIM))
    assert pa.shape == (len(ACTS),) and np.isclose(pa.sum(), 1.0)
    assert np.isclose(pe.sum(), 1.0)
    assert 0.0 < mu < 1.0


def test_policy_gradient_matches_finite_differences() -> None:
    rng = np.random.default_rng(1)
    net = PolicyNet(8, rng)
    x = rng.uniform(0, 1, FEATURE_DIM)
    _, info = net.sample(x, rng, sigma=0.15)
    adv, beta, eps = 0.7, 0.05, 1e-6
    grads = net.log_prob_entropy_grads(x, info, adv, beta)
    for name in ("W1", "Wo", "b2"):
        param = net.params[name]
        idx = tuple(0 for _ in range(param.ndim))
        original = param[idx]
        param[idx] = original + eps
        up = net.objective(x, info, adv, beta)
        param[idx] = original - eps
        down = net.objective(x, info, adv, beta)
        param[idx] = original
        numeric = (up - down) / (2 * eps)
        assert grads[name][idx] == pytest.approx(numeric, rel=1e-4, abs=1e-7)


def test_policy_json_round_trip_gives_identical_outputs(tmp_path: Path) -> None:
    net = PolicyNet(16, np.random.default_rng(2))
    path = tmp_path / "policy.json"
    net.save_json(path)
    loaded = PolicyNet.load_json(path)
    x = np.linspace(0, 1, FEATURE_DIM)
    for a, b in zip(net.distributions(x), loaded.distributions(x), strict=True):
        assert np.allclose(a, b)


def test_adam_ascent_increases_objective() -> None:
    rng = np.random.default_rng(3)
    net = PolicyNet(8, rng)
    x = rng.uniform(0, 1, FEATURE_DIM)
    _, info = net.sample(x, rng, sigma=0.15)
    before = net.objective(x, info, adv=1.0, beta=0.0)
    opt = Adam(net.params, lr=0.05)
    grads = net.log_prob_entropy_grads(x, info, 1.0, 0.0)
    total = zero_grads(net.params)
    add_grads(total, grads)
    opt.step(net.params, total)
    assert net.objective(x, info, adv=1.0, beta=0.0) > before


# ------------------------------------------------------------------ rl loop


def test_reward_pushes_toward_the_target_win_rate() -> None:
    above_win = episode_reward(True, False, False, 0.9, CFG)
    above_loss = episode_reward(False, False, False, 0.9, CFG)
    below_win = episode_reward(True, False, False, 0.1, CFG)
    below_loss = episode_reward(False, False, False, 0.1, CFG)
    assert above_win < above_loss
    assert below_win > below_loss


def test_reward_penalizes_early_and_impossible() -> None:
    base = episode_reward(False, False, False, 0.5, CFG)
    assert episode_reward(False, True, False, 0.5, CFG) < base
    assert episode_reward(False, False, True, 0.5, CFG) < base


def _result(style: str, win: bool) -> EpisodeResult:
    return EpisodeResult(
        style=style,
        win=win,
        accused="",
        actions_before_accusation=0,
        early=False,
        impossible=False,
        crime_known=win,
        correct_by_turn=[],
        tracker_known=[],
        truth_known=[],
    )


def test_style_calibration_uses_each_styles_own_win_rate() -> None:
    results = [
        _result("metodico", True),
        _result("metodico", True),
        _result("agressivo", False),
        _result("agressivo", False),
    ]
    assert group_win_rates(results, "style") == [1.0, 1.0, 0.0, 0.0]
    assert group_win_rates(results, "batch") == [0.5] * 4


def test_training_is_deterministic_for_a_seed() -> None:
    small = MindConfig(train_steps=3, batch_size=4)
    bank_a, logs_a = train(small, seed=5, pool=POOL)
    bank_b, logs_b = train(small, seed=5, pool=POOL)
    assert [entry.win_rate for entry in logs_a] == [entry.win_rate for entry in logs_b]
    assert np.allclose(bank_a[0].params["W1"], bank_b[0].params["W1"])


def test_summary_reports_standard_error_consistent_with_rate() -> None:
    game = _game("metodico", seed=1)
    result = game.run(rule_based)
    summary = summarize("rule_based", "metodico", [Played(POOL[0], result)] * 4)
    assert summary.games == 4
    assert summary.win_se == pytest.approx(0.0)
