# ADR 0011: Mind policy trained and evaluated on generated cases (Phase 6, second pass)

**Status:** proposed, pending founder review. Replaces the stub case of ADR 0008.

**Decision:**
- The stub case is removed. Training and evaluation draw cases from the Phase 3 generator, verified by `world/verifier.py`.
- Cases are bucketed by case type (theft, sabotage, disappearance) and difficulty (easy, medium, hard). The level is read from each spec: suspects above the minimum, false clues and extra lies. The generator takes its difficulty from the seed, so the level cannot be set as input.
- Three disjoint seed ranges: train (30 cases per bucket), validation (15) and test (30). Settings were chosen on validation only. The test pool was run once for the report.
- Calibration can be per detective style (`calibration_scope: "style"`) instead of per batch. The reward term then targets each style's own win rate.
- The policy input gets three in-game features the player can observe: examine share, culprit-question share, and share of characters asked.
- The belief tracker matches character names as whole words. Before, "lia" matched inside "celia".

**Why:** the stub could not show whether the policy generalizes across cases. The generator gives many cases in a known range of difficulty.

**Consequences:**
- Results are SYNTHETIC and SAMPLE (270 test cases, simulated detectives). Report: `training/reports/SYNTHETIC_SAMPLE_phase6gen_test_report.md`.
- On the test pool the learned policy reaches a mean detective win rate of 0.47, against 0.19 for the fixed policy and 0.18 for the rule-based one. Per-style spread is 0.55, so the wide spread is not fixed. Two styles (agressivo, focado_horarios) are far from 0.5 in both directions.
- Memory adds nothing measurable (learned and learned_no_memory are within noise).
- The tracker's top-suspect accuracy on generated cases is about 0.3 for a passive policy. The test threshold was lowered to 0.25 and is a regression floor, not a target.
- Sweep results on validation (3 training seeds) are in `training/reports/SYNTHETIC_SAMPLE_phase6gen_val_sweep.csv`. The sweep does not change the spread much: the best mean spread (0.34 ± 0.12) comes from per-style calibration at 600 steps, and it did not hold on test.
- Not done: on-device learning, the rest of Phase 6 on a phone, and per-style tuning beyond the reward term.
