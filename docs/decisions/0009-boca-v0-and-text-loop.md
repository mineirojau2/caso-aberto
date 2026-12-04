# ADR 0009: Boca v0 baseline and the text dialogue loop (Phase 4)

**Status:** proposed for founder review. Text loop in Python only; the Android `sample` app is not changed.

**Context:** Phase 4 needs a playable text interrogation with a small general-purpose model as the baseline for Phase 5 (CLAUDE.md sections 5.3, 5.4, 8). The Phase 1 spike used Qwen2.5-0.5B-Instruct Q4_K_M in llama.cpp (ADR 0006), but the runtime choice is still open.

**Decision:**
- Mente v0 is a rule-based policy (`training/caso_training/dialogue/policy_rules.py`). It reads only the truth table and the planned lies, so each act it picks is accepted by the fiscal. Beliefs about the player are not used; the belief tracker is a Phase 6 module.
- Boca v0 is Qwen2.5-0.5B-Instruct (Apache-2.0), chat format, greedy decoding, through transformers at revision `7ae557604adf67be50417f59c2c2f167def9a775`. The prompt carries the character sheet, the act gloss, the content to say and the emotion. The character's secret is left out of the prompt.
- The text loop (`dialogue/loop.py`) runs Mundo (Phase 3 generator, verifier first) -> Mente -> Boca -> fiscal. Each reply is checked against the act: rooms and times must match the claim, no meta terms, length within `max_words`. A failing line is regenerated, up to 3 attempts. If all fail, a template line is used and the turn is marked `fallback_used`.
- Every turn is a `TurnRecord` (schema 0.1). Diagnostics (attempts, issues, raw outputs, times) are kept in a separate structure, because the schema has no field for them.
- Metrics (`dialogue/metrics.py`) are lexical proxies: act fidelity, persona, contradictions (first raw line and final line), length, latency. The LLM judge is not built or run. It is planned for the development environment and must be validated against the founder's hand sample (`training/reports/SAMPLE_phase4_hand_review_pending.csv`), which is still empty.

**Results (SAMPLE, not a device measurement):** see `training/reports/SAMPLE_phase4_*`. 10 generated cases, 40 turns, host CPU. The template-only control gives 1.00 on the lexical fidelity by construction. The Qwen run gives 42% of raw lines that fail a factual check (mostly a missing time or room), 0% of final lines that fail, and 42% of turns that end in the template fallback.

**Why:**
- A rule Mente keeps the factual layer checkable before any learned component exists (CLAUDE.md 5.2).
- Qwen2.5-0.5B is already in the project, Apache-2.0, and small enough for the baseline. Using transformers here avoids a llama.cpp build for a first comparison.

**Consequences and deviations:**
- Boca v0 runs fp32 weights, not the quantized Q4_K_M GGUF the Phase 1 spike used. The brief asks for a quantized baseline, so this is a deviation. The quantized comparison (llama.cpp, the ADR 0006 candidates) is still open.
- The lexical fidelity metric does not read negation or meaning. A line such as "Não posso negar acusações" with the right room and time passes. The judge and the hand sample are the only check for meaning, so the fidelity number is not evidence of quality yet.
- The character sheet has no personality or speech fields in the case generator yet. `sheet_for` builds a placeholder sheet from the role.
- Torch and transformers are optional (not in `pyproject.toml`) to keep CI light. The SAMPLE run needs them installed by hand, see the report's environment block.
- No device measurement exists. Latency numbers come from the host CPU.
