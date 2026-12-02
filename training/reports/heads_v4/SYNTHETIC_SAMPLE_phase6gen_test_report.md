# SYNTHETIC_SAMPLE: Phase 6 on generated cases (test pool)

All numbers come from a real run of `caso_training.mind.evaluate` with fixed seeds. The games are simulated detectives against cases from the Phase 3 generator, not player data. The pools are small (see below), so the results are a sample. Standard error is shown after each win rate.

- Split: test (train pool is always the training split)
- Cases: 270 evaluation cases, 270 training cases; each style plays every evaluation case once per policy
- Seed: 20261201; training steps: 600; batch: 32; calibration scope: style
- Target detective win rate: 0.5
- Policy parameters: 9825 in 5 network(s); JSON size: 203015 bytes
- Training and evaluation wall time: 53.6 s (container CPU)

## Win rate by policy and detective style (target 0.5)

| policy | metodico | agressivo | aleatorio | focado_horarios | focado_motivos | mean | spread (max-min) |
|---|---|---|---|---|---|---|---|
| fixed_omit | 0.430 ±0.030 | 0.000 ±0.000 | 0.163 ±0.022 | 0.000 ±0.000 | 0.348 ±0.029 | 0.188 | 0.430 |
| rule_based | 0.430 ±0.030 | 0.000 ±0.000 | 0.152 ±0.022 | 0.000 ±0.000 | 0.293 ±0.028 | 0.175 | 0.430 |
| uniform_random | 0.493 ±0.030 | 0.211 ±0.025 | 0.315 ±0.028 | 0.544 ±0.030 | 0.359 ±0.029 | 0.384 | 0.333 |
| learned | 0.500 ±0.030 | 0.256 ±0.027 | 0.411 ±0.030 | 0.474 ±0.030 | 0.437 ±0.030 | 0.416 | 0.244 |
| learned_no_memory | 0.500 ±0.030 | 0.256 ±0.027 | 0.411 ±0.030 | 0.652 ±0.029 | 0.437 ±0.030 | 0.451 | 0.396 |

## Win rate by case type and difficulty (mean over the five styles)

| case type | level | fixed_omit | rule_based | uniform_random | learned | learned_no_memory |
|---|---|---|---|---|---|---|
| theft | easy | 0.307 | 0.307 | 0.573 | 0.620 | 0.653 |
| theft | medium | 0.153 | 0.140 | 0.360 | 0.340 | 0.373 |
| theft | hard | 0.080 | 0.080 | 0.233 | 0.267 | 0.300 |
| sabotage | easy | 0.320 | 0.293 | 0.520 | 0.540 | 0.567 |
| sabotage | medium | 0.147 | 0.147 | 0.360 | 0.400 | 0.420 |
| sabotage | hard | 0.120 | 0.113 | 0.267 | 0.293 | 0.353 |
| disappearance | easy | 0.233 | 0.207 | 0.493 | 0.487 | 0.520 |
| disappearance | medium | 0.193 | 0.173 | 0.353 | 0.447 | 0.487 |
| disappearance | hard | 0.140 | 0.113 | 0.300 | 0.347 | 0.387 |

## Caught too early, case made impossible, tracker accuracy (learned policy)

| style | early win | impossible | actions before accusation | tracker top suspect correct | tracker known-fact precision | tracker known-fact recall |
|---|---|---|---|---|---|---|
| metodico | 0.000 | 0.000 | 9.89 | 0.195 | 0.890 | 1.000 |
| agressivo | 0.007 | 0.000 | 8.21 | 0.094 | 0.978 | 1.000 |
| aleatorio | 0.000 | 0.000 | 9.58 | 0.443 | 0.902 | 1.000 |
| focado_horarios | 0.000 | 0.000 | 10.00 | 0.329 | 0.948 | 1.000 |
| focado_motivos | 0.000 | 0.000 | 9.19 | 0.340 | 0.889 | 1.000 |

## Adaptation to each detective style (returning player, windows of games)

| policy | style | first window | last window | games to target (±tolerance) |
|---|---|---|---|---|
| learned | metodico | 0.400 | 0.680 | 25 |
| learned | agressivo | 0.320 | 0.200 | not_reached |
| learned | aleatorio | 0.280 | 0.280 | 50 |
| learned | focado_horarios | 0.600 | 0.480 | 25 |
| learned | focado_motivos | 0.240 | 0.520 | 50 |
| learned_no_memory | metodico | 0.400 | 0.680 | 25 |
| learned_no_memory | agressivo | 0.320 | 0.200 | not_reached |
| learned_no_memory | aleatorio | 0.280 | 0.240 | 75 |
| learned_no_memory | focado_horarios | 0.720 | 0.560 | 100 |
| learned_no_memory | focado_motivos | 0.240 | 0.520 | 50 |

## Training curve (learned policy, every 50 steps)

| step | batch win rate | early rate | impossible rate | mean reward |
|---|---|---|---|---|
| 0 | 0.406 | 0.000 | 0.000 | -0.438 |
| 50 | 0.469 | 0.000 | 0.000 | -0.312 |
| 100 | 0.688 | 0.000 | 0.000 | -0.375 |
| 150 | 0.438 | 0.000 | 0.000 | -0.500 |
| 200 | 0.312 | 0.000 | 0.000 | -0.438 |
| 250 | 0.594 | 0.000 | 0.000 | -0.438 |
| 300 | 0.406 | 0.000 | 0.000 | -0.562 |
| 350 | 0.469 | 0.000 | 0.000 | -0.062 |
| 400 | 0.344 | 0.000 | 0.000 | -0.562 |
| 450 | 0.312 | 0.000 | 0.000 | -0.375 |
| 500 | 0.438 | 0.000 | 0.000 | -0.562 |
| 550 | 0.438 | 0.000 | 0.000 | -0.625 |
| 599 | 0.469 | 0.000 | 0.000 | -0.375 |

Raw data: `SYNTHETIC_SAMPLE_phase6gen_test_eval.csv`, `_adaptation.csv`, `_training.csv`.


## Style estimator (learned policy, end of each game)

| style | games | estimate correct |
|---|---|---|
| metodico | 270 | 1.000 |
| agressivo | 270 | 1.000 |
| aleatorio | 270 | 0.922 |
| focado_horarios | 270 | 1.000 |
| focado_motivos | 270 | 1.000 |
| all | 1350 | 0.984 |