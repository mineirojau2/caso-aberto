"""Tests for the Phase 6 mind package: tracker, game, policy, RL loop and configuration."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from caso_training.contracts import validate
from caso_training.mind.baselines import fixed_omit, rule_based
from caso_training.mind.belief import BeliefTracker, Observation
from caso_training.mind.config import MindConfig
from caso_training.mind.detectives import STYLES
from caso_training.mind.evaluate import summarize
from caso_training.mind.game import ACTS, FEATURE_DIM, Game, Response
from caso_training.mind.policy import Adam, PolicyNet, add_grads, zero_grads
from caso_training.mind.rl import episode_reward, train
from caso_training.mind.stub_case import crime_fact_id, make_stub_case

CONFIG_PATH = Path(__file__).resolve().parents[1] / "configs" / "mind_phase6.json"
CFG = MindConfig()


def _game(style: str = "metodico", seed: int = 0) -> Game:
    return Game(make_stub_case(), style, CFG, np.random.default_rng(seed), {})


def _fixed(act: str, intensity: float = 0.2, emotion: str = "neutral") -> Response:
    return Response(act, emotion, intensity)


# ----------------------------------------------------------------- stub case


def test_stub_case_validates_against_case_spec() -> None:
    assert validate("CaseSpec", make_stub_case()) == []


def test_crime_fact_is_first_fact_on_solution_path() -> None:
    assert crime_fact_id(make_stub_case()) == "f1"


# ------------------------------------------------------------------- config


def test_default_config_file_loads() -> None:
    cfg = MindConfig.from_json(CONFIG_PATH)
    assert cfg.styles == ("metodico", "agressivo", "aleatorio", "focado_horarios", "focado_motivos")


def test_unknown_config_key_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text('{"target_win_rat": 0.5}', encoding="utf-8")
    with pytest.raises(ValueError, match="unknown config keys"):
        MindConfig.from_json(path)


# ------------------------------------------------------------------ tracker


def test_tracker_learns_facts_and_suspects_mentioned_character() -> None:
    case = make_stub_case()
    tracker = BeliefTracker(case, ["seu_ary", "celia", "lurdes"])
    tracker.update(Observation(new_facts=("f1",)))
    assert tracker.known_facts == ["f1"]
    assert tracker.suspicion("seu_ary") > tracker.suspicion("lurdes")
    assert tracker.top_suspect() == "seu_ary"


def test_contradiction_raises_suspicion_of_the_speaker() -> None:
    case = make_stub_case()
    base = BeliefTracker(case, ["seu_ary", "celia", "lurdes"])
    contra = BeliefTracker(case, ["seu_ary", "celia", "lurdes"])
    base.update(Observation(target="seu_ary", act="deny"))
    contra.update(Observation(target="seu_ary", act="deny", contradicted=True))
    assert contra.suspicion("seu_ary") > base.suspicion("seu_ary")


def test_belief_state_matches_contract() -> None:
    case = make_stub_case()
    tracker = BeliefTracker(case, ["seu_ary", "celia", "lurdes"])
    tracker.update(Observation(new_facts=("f2",)))
    assert validate("BeliefState", tracker.to_belief_state("cozinha")) == []


def test_tracker_accuracy_on_simulated_games_with_known_truth() -> None:
    """Accuracy test: each simulated game's true culprit and true known facts are known.

    Thresholds are regression floors set below the values from the real run in
    reports/SYNTHETIC_SAMPLE_phase6_report.md (fixed seeds, stub case).
    """
    results = []
    for k in range(200):
        for style in CFG.styles:
            rng = np.random.default_rng([CFG.seed, 7, k, CFG.styles.index(style)])
            results.append(Game(make_stub_case(), style, CFG, rng, {}).run(fixed_omit))
    correct = [c for r in results for c in r.correct_by_turn[2:]]
    top_acc = float(np.mean(correct))
    precisions = []
    recalls = []
    for r in results:
        known, truth = set(r.tracker_known), set(r.truth_known)
        inter = len(known & truth)
        precisions.append(inter / len(known) if known else 1.0)
        recalls.append(inter / len(truth) if truth else 1.0)
    assert top_acc >= 0.5
    assert float(np.mean(precisions)) >= 0.85
    assert float(np.mean(recalls)) >= 0.99


# --------------------------------------------------------------------- game


def test_same_seed_gives_same_episode() -> None:
    a = _game("aleatorio", seed=3).run(rule_based)
    b = _game("aleatorio", seed=3).run(rule_based)
    assert a.accused == b.accused and a.win == b.win
    assert a.correct_by_turn == b.correct_by_turn


def test_culprit_reveal_on_crime_teaches_the_detective_the_crime() -> None:
    game = _game()
    steps: list[object] = []
    game._ask("seu_ary", "crime", lambda f: _fixed("reveal"), steps)  # type: ignore[arg-type]
    assert "f1" in game.learned
    assert "f1" in game.tracker.known_facts


def test_deny_is_contradicted_once_the_crime_is_known() -> None:
    game = _game()
    game.learned.add("f1")
    before = game.tracker.suspicion("seu_ary")
    game._ask("seu_ary", "crime", lambda f: _fixed("deny"), [])  # type: ignore[arg-type]
    assert game.tracker.suspicion("seu_ary") - before > 0.3


def test_strong_anger_silences_witnesses_and_destroys_crime_clues() -> None:
    game = _game()
    game._ask("seu_ary", "other", lambda f: _fixed("get_angry", 0.95, "angry"), [])  # type: ignore[arg-type]
    assert game.witnesses_silenced
    assert not game._crime_clue_alive()
    assert game._is_impossible()


def test_deflection_raises_suspicion_of_a_scapegoat() -> None:
    game = _game()
    scapegoat = game._scapegoat()
    assert scapegoat != "seu_ary"
    before = game.tracker.suspicion(scapegoat)
    game._ask("seu_ary", "crime", lambda f: _fixed("deflect", 0.5, "nervous"), [])  # type: ignore[arg-type]
    assert game.tracker.suspicion(scapegoat) > before


def test_features_have_expected_shape_and_range() -> None:
    game = _game()
    x = game.features("crime")
    assert x.shape == (FEATURE_DIM,)
    assert np.all(x >= 0.0) and np.all(x <= 1.0)


@pytest.mark.parametrize("style", sorted(STYLES))
def test_every_style_finishes_an_episode(style: str) -> None:
    result = _game(style, seed=11).run(rule_based)
    assert result.accused in {"seu_ary", "celia", "lurdes"}
    assert 0 <= result.actions_before_accusation <= CFG.max_turns


def test_memory_is_updated_per_style() -> None:
    memory: dict[str, np.ndarray] = {}
    Game(make_stub_case(), "agressivo", CFG, np.random.default_rng(0), memory).run(rule_based)
    assert "agressivo" in memory and memory["agressivo"].shape == (3,)


# ------------------------------------------------------------------- policy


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
    # Above target: a detective win is worse than a loss. Below target: the reverse.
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


def test_training_is_deterministic_for_a_seed() -> None:
    small = MindConfig(train_steps=4, batch_size=4)
    net_a, logs_a = train(small, seed=5)
    net_b, logs_b = train(small, seed=5)
    assert [entry.win_rate for entry in logs_a] == [entry.win_rate for entry in logs_b]
    assert np.allclose(net_a.params["W1"], net_b.params["W1"])


def test_summary_reports_standard_error_consistent_with_rate() -> None:
    result = _game("metodico", seed=1).run(rule_based)
    summary = summarize("rule_based", "metodico", [result] * 4)
    assert summary.games == 4
    assert summary.win_se == pytest.approx(0.0)
