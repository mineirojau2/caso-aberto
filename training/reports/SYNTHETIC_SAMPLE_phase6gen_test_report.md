# SYNTHETIC_SAMPLE: Phase 6 on generated cases (test pool)

All numbers come from a real run of `caso_training.mind.evaluate` with fixed seeds. The games are simulated detectives against cases from the Phase 3 generator, not player data. The pools are small (see below), so the results are a sample. Standard error is shown after each win rate.

- Split: test (train pool is always the training split)
- Cases: 270 evaluation cases, 270 training cases; each style plays every evaluation case once per policy
- Seed: 20261201; training steps: 600; batch: 32; calibration scope: style
- Target detective win rate: 0.5
- Policy parameters: 1965; JSON size: 40541 bytes
- Training and evaluation wall time: 17.2 s (container CPU)

## Win rate by policy and detective style (target 0.5)

| policy | metodico | agressivo | aleatorio | focado_horarios | focado_motivos | mean | spread (max-min) |
|---|---|---|---|---|---|---|---|
| fixed_omit | 0.430 ±0.030 | 0.000 ±0.000 | 0.163 ±0.022 | 0.000 ±0.000 | 0.348 ±0.029 | 0.188 | 0.430 |
| rule_based | 0.430 ±0.030 | 0.000 ±0.000 | 0.152 ±0.022 | 0.000 ±0.000 | 0.293 ±0.028 | 0.175 | 0.430 |
| uniform_random | 0.474 ±0.030 | 0.204 ±0.025 | 0.270 ±0.027 | 0.381 ±0.030 | 0.356 ±0.029 | 0.337 | 0.270 |
| learned | 0.500 ±0.030 | 0.248 ±0.026 | 0.385 ±0.030 | 0.796 ±0.025 | 0.437 ±0.030 | 0.473 | 0.548 |
| learned_no_memory | 0.500 ±0.030 | 0.244 ±0.026 | 0.385 ±0.030 | 0.793 ±0.025 | 0.437 ±0.030 | 0.472 | 0.548 |

## Win rate by case type and difficulty (mean over the five styles)

| case type | level | fixed_omit | rule_based | uniform_random | learned | learned_no_memory |
|---|---|---|---|---|---|---|
| theft | easy | 0.307 | 0.307 | 0.527 | 0.660 | 0.653 |
| theft | medium | 0.153 | 0.140 | 0.307 | 0.433 | 0.433 |
| theft | hard | 0.080 | 0.080 | 0.193 | 0.313 | 0.313 |
| sabotage | easy | 0.320 | 0.293 | 0.460 | 0.607 | 0.607 |
| sabotage | medium | 0.147 | 0.147 | 0.313 | 0.480 | 0.473 |
| sabotage | hard | 0.120 | 0.113 | 0.213 | 0.360 | 0.360 |
| disappearance | easy | 0.233 | 0.207 | 0.440 | 0.540 | 0.540 |
| disappearance | medium | 0.193 | 0.173 | 0.307 | 0.480 | 0.480 |
| disappearance | hard | 0.140 | 0.113 | 0.273 | 0.387 | 0.387 |

## Caught too early, case made impossible, tracker accuracy (learned policy)

| style | early win | impossible | actions before accusation | tracker top suspect correct | tracker known-fact precision | tracker known-fact recall |
|---|---|---|---|---|---|---|
| metodico | 0.000 | 0.000 | 9.89 | 0.195 | 0.890 | 1.000 |
| agressivo | 0.000 | 0.000 | 8.70 | 0.144 | 0.985 | 1.000 |
| aleatorio | 0.000 | 0.000 | 9.60 | 0.447 | 0.902 | 1.000 |
| focado_horarios | 0.000 | 0.000 | 9.98 | 0.804 | 0.922 | 1.000 |
| focado_motivos | 0.000 | 0.000 | 9.19 | 0.338 | 0.889 | 1.000 |

## Adaptation to each detective style (returning player, windows of games)

| policy | style | first window | last window | games to target (±tolerance) |
|---|---|---|---|---|
| learned | metodico | 0.400 | 0.680 | 25 |
| learned | agressivo | 0.320 | 0.200 | not_reached |
| learned | aleatorio | 0.320 | 0.280 | 50 |
| learned | focado_horarios | 0.800 | 0.800 | not_reached |
| learned | focado_motivos | 0.240 | 0.520 | 50 |
| learned_no_memory | metodico | 0.400 | 0.680 | 25 |
| learned_no_memory | agressivo | 0.320 | 0.200 | not_reached |
| learned_no_memory | aleatorio | 0.320 | 0.280 | 50 |
| learned_no_memory | focado_horarios | 0.800 | 0.720 | not_reached |
| learned_no_memory | focado_motivos | 0.240 | 0.520 | 50 |

## Training curve (learned policy, every 50 steps)

| step | batch win rate | early rate | impossible rate | mean reward |
|---|---|---|---|---|
| 0 | 0.406 | 0.000 | 0.000 | -0.250 |
| 50 | 0.406 | 0.000 | 0.000 | -0.312 |
| 100 | 0.500 | 0.000 | 0.000 | -0.375 |
| 150 | 0.406 | 0.000 | 0.031 | -0.500 |
| 200 | 0.344 | 0.000 | 0.000 | -0.562 |
| 250 | 0.312 | 0.000 | 0.000 | -0.375 |
| 300 | 0.594 | 0.000 | 0.000 | -0.500 |
| 350 | 0.406 | 0.000 | 0.000 | -0.500 |
| 400 | 0.406 | 0.000 | 0.000 | -0.312 |
| 450 | 0.344 | 0.000 | 0.000 | -0.312 |
| 500 | 0.469 | 0.000 | 0.000 | -0.062 |
| 550 | 0.469 | 0.000 | 0.000 | -0.500 |
| 599 | 0.344 | 0.000 | 0.000 | -0.500 |

Raw data: `SYNTHETIC_SAMPLE_phase6gen_test_eval.csv`, `_adaptation.csv`, `_training.csv`.
