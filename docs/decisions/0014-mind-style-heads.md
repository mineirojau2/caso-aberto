# ADR 0014: One policy head per detective style, chosen by a style estimate (Phase 6, fourth pass)

**Status:** proposed, pending founder review. Approved in principle by the founder on 2026-12-01 (one head per style, conditioned on the estimated style). Result is mixed: it reduces the spread, but it lowers the mean. Extends ADR 0011 and 0013.

**Decision (what was built):**
- **Style estimator** (`Game.estimate_style`). The detective's observable questions and examinations are replayed against each style's rule: a deterministic style is likely to make the action its rule picks; the random style is uniform over its legal options. The estimate is the style with the highest likelihood of the history so far. It never reads the detective's hidden style.
- **One head per style** (`MindConfig.style_heads`). Each culprit answer is produced by the head of the estimated style, and only that head learns from it. Baseline (`style_heads: false`) is the single shared network of ADR 0011, unchanged.
- **Tracker reveal evidence** (`MindConfig.reveal_evidence`, default 0). A culprit's `reveal` of the crime gives the belief tracker evidence against the culprit. This was added as a separate knob, because the diagnosis in ADR 0013 pointed at it. It is a tracker change, not an architecture change, and it is reported separately below.
- Export: a head bank is written as one JSON with `style_order` and one `heads` entry per style (`schema_version` 0.2).

**Validation** (`training/reports/heads_v4/SYNTHETIC_SAMPLE_phase6gen_val_grid_heads.csv`, `..._val_grid_reveal.csv`; three training seeds each):
- The shared baseline reproduces ADR 0013 exactly (mean 0.429, spread 0.343).
- Heads alone (calibration weight 2): mean 0.399, spread 0.291. Calibration weight 4: mean 0.423, spread 0.442. Weight 8: mean 0.423, spread 0.398.
- Heads with reveal evidence 1.0: mean 0.438, spread 0.333, mean absolute deviation 0.081. This is the only setting that met the rule fixed in ADR 0013 (mean at least 0.429 and a smaller deviation than 0.102). It was selected on validation.
- Reveal evidence 2.0 drops agressivo to 0.17 (mean 0.435, spread 0.496). Heads with reveal 1.0 and calibration weight 4: mean 0.439, deviation 0.097.
- The estimator was checked on validation games (rule-based culprit responses): 98.7% of games end with the right style estimate. Metodico, agressivo, focado_horarios and focado_motivos are 100%; aleatorio is 93%.

**Test pool (run once, for the selected candidate only):** `training/reports/heads_v4/SYNTHETIC_SAMPLE_phase6gen_test_report.md`. Same seeds and 270 cases as ADR 0011.

| policy | metodico | agressivo | aleatorio | focado_horarios | focado_motivos | mean | spread |
|---|---|---|---|---|---|---|---|
| ADR 0011 learned (shared head, reveal 0) | 0.500 | 0.248 | 0.385 | 0.796 | 0.437 | 0.473 | 0.548 |
| ADR 0014 candidate (heads, reveal 1.0) | 0.500 | 0.256 | 0.411 | 0.474 | 0.437 | 0.416 | 0.244 |
| ADR 0014 candidate, no memory | 0.500 | 0.256 | 0.411 | 0.652 | 0.437 | 0.451 | 0.396 |

Standard errors are about ±0.03 per style.

**Reading the test result:**
- The spread fell from 0.55 to 0.24, and the mean deviation from 0.5 fell from about 0.145 to 0.084. The spread fell mostly because focado_horarios went down from 0.80 to 0.47, not because agressivo went up. Agressivo stays at 0.26.
- The mean fell from 0.473 to 0.416. The rule in ADR 0013 said a change must not lower the mean. This candidate does, on test, so **it does not meet the goal**.
- The comparison is confounded: this run changes both the heads and the tracker reveal evidence, and no run isolated them on test. The validation grid suggests that the heads alone do not help agressivo, and that reveal evidence alone does not either (it only lowers agressivo when it is large).
- Caught-too-early and impossible-case rates stay at 0 (except one early win for agressivo, 0.007).
- The estimator is accurate here (98.4% on test games), but the simulated detectives follow their rules exactly. Real players will be noisier, so this is an optimistic number.

**Consequences:**
- Default configuration unchanged (`style_heads: false`, `reveal_evidence: 0.0`). The candidate lives in `configs/mind_phase6_gen_heads_reveal.json`.
- The test pool has now been used for the candidate. Do not use it again to choose a setting. Any further change needs a new pool or a new seed range, and that choice belongs to the founder.
- Not done: separate test runs of heads-only and reveal-only (they would spend the held-out pool again), on-device learning, and a learned style estimator (the replay estimator is hand-written).
