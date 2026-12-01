# ADR 0002: Mind policy and simulated detectives (Phase 6)

**Status:** accepted for Phase 6 (pending founder review).

**Decision:**
- The dialogue policy is a small numpy MLP (two tanh layers, 1,869 parameters) that outputs a DialogAct, an emotion label and an intensity. Training is offline REINFORCE with a batch baseline and an entropy bonus. Weights are exported to JSON.
- The belief tracker sees only observable events (answers, contradictions, facts learned). Its errors are measured against the simulated truth, which includes a simulated memory loss the tracker cannot see.
- Five simulated detective styles (metodico, agressivo, aleatorio, focado_horarios, focado_motivos) drive the games. The policy gets a per-style memory of past games as input, so it can adapt to a returning player.
- The reward is a per-episode sum of an early-catch penalty, an impossible-case penalty, and a directional calibration term toward the target win rate. A batch-wide term was rejected because the baseline cancels it.
- Phase 3 is not built yet, so the case is a hand-written stub that validates against `schemas/case_spec.schema.json`. `make_stub_case(seed)` is the interface the real generator must keep.

**Why:** numpy is enough for a policy this size and keeps the phone runtime plain. Per-episode rewards make the calibration term learnable.

**Consequences:**
- Every result is SYNTHETIC and, because the case set is one stub, SAMPLE. The report is `training/reports/SYNTHETIC_SAMPLE_phase6_report.md`.
- On-device learning (CLAUDE.md section 8, Phase 6) is not implemented. Only export is. Memory, time and battery on a phone are not measured.
- numpy is a new pinned dependency (BSD-3-Clause), recorded in `docs/third_party.md`.
