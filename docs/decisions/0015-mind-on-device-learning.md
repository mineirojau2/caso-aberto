# 0015: on-device learning of the mind policy (Phase 6)

Status: proposed. Not wired into the apps. The default config is off.

## Context

CLAUDE.md section 8, Phase 6, asks for a policy that keeps learning on the phone from the player's
own games, with time and energy limits, a reset, and a measured cost. The offline policy
(`training/caso_training/mind`, PR 57) is numpy only. Its exported JSON is weights plus two
activation functions, so it can run on the phone without a framework.

## Decision

1. `engine/mind-learner` is a pure Kotlin/JVM module (no Android APIs), like `dialogue-core` and
   `orchestrator`. It has:
   - `PolicyNet`: forward pass, objective and gradient of the policy, and load/export of the
     `mind_policy` 0.1 JSON. Parameters are one flat array.
   - `MindLearner`: one REINFORCE step with Adam per finished game, the same update as
     `rl.py` for one game at a time. The reward is `rl.episode_reward`, with a running win rate
     in place of the batch rate, because a phone has one player.
2. Limits, checked before every update:
   - only while charging and idle, with battery at or above `minBatteryPercent`;
   - at most `maxUpdatesPerSession` updates and `maxUpdateMillisPerSession` of update time per
     session (`newSession()` starts a new one);
   - `reset()` returns to the shipped weights and a fresh optimizer.
3. `LearnerConfig.enabled` is false by default. With it false, `learn()` changes nothing.
4. Adam moments are not persisted. After a restart the optimizer starts fresh. The learned weights
   are exported with `exportJson()` for the app to store.

## Evidence

- `caso_training.mind.device_fixture` writes a seeded golden file
  (`engine/mind-learner/src/test/resources/policy_fixture.json`) with the forward pass, objective
  and gradients from numpy. `MindLearnerTest.matchesPythonFixture` checks the Kotlin code against it
  to 1e-9. `tests/test_device_fixture.py` checks that the file is reproducible.
- `gradientMatchesFiniteDifferences`: analytic gradient against central differences.
- Budget, reset and default-off tests, plus a sanity test: on a fixed input, the policy learns to
  avoid the action that gets it caught early.

These are checks on the host JVM. They are not device measurements.

## Not decided

- Memory, time and battery on a phone: pending a physical device run (CLAUDE.md section 9).
  Nothing in this ADR is a device number.
- Where the app stores the learned JSON, and when to show the reset option: Phase 9 (game) work.
- Whether a per-game update is enough, or the app should batch several games per update. One
  update per game is the simplest; it can be changed after a real run.
- The learner does not clip gradients. Adam already normalises their size; check on real games.
