# ADR 0013: Validation search for narrowing the per-style spread of the mind policy (Phase 6, third pass)

**Status:** proposed, pending founder review. Negative result on validation. Extends ADR 0011.

**Context:** ADR 0011 left one gap open: the learned policy reaches a mean detective win rate near 0.5 on the test pool (0.47), but the per-style spread is 0.55 (agressivo 0.25, focado_horarios 0.80). The goal of this pass was to bring each style closer to 0.5 without lowering the mean.

**Decision:**
- Tuning used the validation pool only (seeds 1000000 onward, 15 cases per bucket). Each setting trained the learned policy with training seeds 1, 2 and 3 and reports the mean, the spread (max - min) and each style's win rate, averaged over those seeds.
- The held-out test pool was **not run** in this pass. No candidate beat the current configuration on the selection rule below, so there was nothing to report on test. Running test once for a setting that does not win on validation would spend the held-out pool for no gain.
- Selection rule, fixed before the search: a candidate must keep the validation mean at or above the current configuration's validation mean (0.429) and must have a smaller mean absolute deviation of the five per-style win rates from 0.5.
- The grid is `caso_training/mind/val_grid.py` with the settings in the report.

**Results (validation, SYNTHETIC, simulated detectives, generated cases):** see `training/reports/SYNTHETIC_SAMPLE_phase6gen_val_grid_v2.csv`. Summary:
- The current configuration (`configs/mind_phase6_gen.json`): mean 0.429, spread 0.343, mean absolute deviation 0.102.
- Learning rate, entropy, hidden size, batch size, memory update rate, training length and calibration weight each move the mean or the spread, but none improves the deviation while keeping the mean. Across the 12 settings, the current configuration has the smallest mean absolute deviation of the five style win rates from 0.5 (0.102); the lowest-deviation alternatives (learning rate 0.003, batch size 64) lower the mean to 0.39 to 0.41. Higher calibration weight (8) and a memory update rate of 0.05 raise the mean to about 0.46 to 0.47 but widen the spread to about 0.5, because agressivo stays near 0.24 and focado_horarios rises to about 0.76.
- Agressivo stays near 0.2 to 0.25 under every setting tested. This points to the policy's inputs or action space, not its optimizer settings: a likely cause is that the policy cannot time a reveal before the detective accuses, and the belief tracker gives a reveal no evidence (hypothesis, not tested).
- A feature experiment added two belief-tracker inputs (the culprit is the top suspect; the highest suspicion of any character). It did not help: at calibration weight 2 the validation mean was 0.445 and the spread 0.435. The change was reverted. The patch is kept at `training/reports/SYNTHETIC_SAMPLE_phase6gen_val_features_v2.patch`.

**Why it matters:** the spread is not a tuning problem. Two of the five styles have a structural gap the policy cannot see in its inputs. The next step is to change what the policy can observe or do, not to search more settings.

**Consequences:**
- No change to the default configuration, the policy, or the exported JSON.
- Not done: the test pool run (reserved for a candidate that wins on validation), per-style calibration beyond the reward term, on-device learning.
- Proposed next steps, for the founder to decide: (1) add a reveal-timing signal for the detective's accusation pressure (how close the top other suspect is to the style's threshold), which the policy cannot see today; (2) give the belief tracker evidence from reveal (currently zero); (3) accept the spread as a known limit for agressivo and report it per style rather than as one number.
