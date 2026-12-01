# SYNTHETIC_SAMPLE: Phase 6 results (simulated detectives, stub case)

All numbers come from a real run of `caso_training.mind.evaluate` with fixed seeds. They are simulated games on one stub case, not player data, and the case set is too small to generalize. Win rate standard error is shown after each rate.

- Seed: 20261201; training steps: 300; batch: 32
- Games per style per policy: 400
- Target detective win rate: 0.5
- Policy parameters: 1869; JSON size: 38477 bytes
- Training wall time for both learned policies: 12.8 s (container CPU)

## Win rate by policy and detective style

| policy | metodico | agressivo | aleatorio | focado_horarios | focado_motivos | mean |
|---|---|---|---|---|---|---|
| fixed_omit | 0.945 ±0.011 | 0.000 ±0.000 | 0.542 ±0.025 | 0.945 ±0.011 | 1.000 ±0.000 | 0.686 |
| rule_based | 0.945 ±0.011 | 0.000 ±0.000 | 0.537 ±0.025 | 0.945 ±0.011 | 1.000 ±0.000 | 0.685 |
| uniform_random | 0.943 ±0.012 | 0.815 ±0.019 | 0.745 ±0.022 | 0.945 ±0.011 | 0.998 ±0.002 | 0.889 |
| learned | 0.203 ±0.020 | 0.065 ±0.012 | 0.340 ±0.024 | 0.940 ±0.012 | 0.838 ±0.018 | 0.477 |
| learned_no_memory | 0.075 ±0.013 | 1.000 ±0.000 | 0.333 ±0.024 | 1.000 ±0.000 | 0.278 ±0.022 | 0.537 |

## Caught too early, case made impossible, tracker accuracy (learned policy)

| style | early win | impossible | actions before accusation | tracker top suspect correct | tracker known-fact precision | tracker known-fact recall |
|---|---|---|---|---|---|---|
| metodico | 0.000 | 0.000 | 9.98 | 0.216 | 0.874 | 1.000 |
| agressivo | 0.000 | 0.000 | 5.58 | 0.551 | 0.993 | 1.000 |
| aleatorio | 0.000 | 0.000 | 9.79 | 0.374 | 0.902 | 1.000 |
| focado_horarios | 0.000 | 0.000 | 9.95 | 0.623 | 0.897 | 1.000 |
| focado_motivos | 0.000 | 0.000 | 6.13 | 0.785 | 0.887 | 1.000 |

## Adaptation to each detective style (returning player, windows of games)

| policy | style | first window | last window | games to target (±tolerance) |
|---|---|---|---|---|
| learned | metodico | 0.200 | 0.280 | 50 |
| learned | agressivo | 0.040 | 0.040 | not_reached |
| learned | aleatorio | 0.320 | 0.360 | 75 |
| learned | focado_horarios | 0.920 | 0.960 | not_reached |
| learned | focado_motivos | 0.560 | 0.760 | 25 |
| learned_no_memory | metodico | 0.080 | 0.080 | not_reached |
| learned_no_memory | agressivo | 1.000 | 1.000 | not_reached |
| learned_no_memory | aleatorio | 0.280 | 0.280 | 100 |
| learned_no_memory | focado_horarios | 1.000 | 1.000 | not_reached |
| learned_no_memory | focado_motivos | 0.120 | 0.280 | not_reached |

## Training curve (learned policy, every 50 steps)

| step | batch win rate | early rate | impossible rate | mean reward |
|---|---|---|---|---|
| 0 | 0.906 | 0.031 | 0.000 | -0.844 |
| 50 | 0.688 | 0.000 | 0.000 | -0.375 |
| 100 | 0.594 | 0.000 | 0.000 | -0.188 |
| 150 | 0.531 | 0.000 | 0.000 | -0.062 |
| 200 | 0.625 | 0.000 | 0.000 | -0.250 |
| 250 | 0.531 | 0.000 | 0.000 | -0.062 |
| 299 | 0.469 | 0.000 | 0.000 | -0.062 |

Raw data: `*_phase6_eval.csv`, `*_phase6_adaptation.csv`, `*_phase6_training.csv`.
