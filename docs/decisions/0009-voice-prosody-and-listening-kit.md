# ADR 0009: Voice prosody mapping and listening test kit

**Status:** proposed for Phase 7 (pending founder review).

**Decision:**

1. The mapping from `PolicyAction` to `ProsodySpec` is a deterministic function in `training/caso_training/prosody.py`. Its numbers live in `training/configs/voice_phase7.json`, validated by `schemas/voice_config.schema.json`. Emotion is interpolated from a neutral baseline by intensity, then the act's delta is added, then the character's tell if it applies.
2. Vocal tells are per character and configurable: which acts or emotions trigger them, the minimum intensity, and their gains. They are deterministic. The Mente may later learn to disguise them (CLAUDE.md 5.5); that is not built here.
3. Speech is planned as segments, one sentence at a time, so synthesis can stream. `ProsodySpec.rate` maps to Piper's `length_scale` as `1 / rate`. Pauses and hesitations are rendered as silence between sentences.
4. The listening kit (`tools/listening_test`) is blinded: sample ids are hashes of seed, case and variant. The volunteer folder holds only audio and the form. The key and the plan stay in `build/internal/`.
5. Piper is an optional runtime adapter, imported only when the kit runs with `--backend piper`. It is not a dependency in `pyproject.toml`. Piper is the internal test runtime under the founder's decision of 2026-12-01 (ADR 0004).

**Why:**

- Configuration instead of constants, as CLAUDE.md section 10 asks. Changes come with a listening test, not a code change.
- Determinism makes the mapping testable and makes the listening comparisons reproducible.
- Piper (piper1-gpl) is GPL-3.0-or-later, and espeak-ng is GPL-3.0. A release choice stays open until the founder decides (ADR 0004). Keeping Piper out of the dependency list and out of shipped code means the kit can run internally without changing that choice.

**Limits and open items:**

- Pitch shift is recorded in `ProsodySpec` but Piper cannot render it. Manifests set `pitch_shift_rendered: false`. A pitch method needs its own decision.
- The Piper adapter has not been run against a voice model. The repository does not contain the voice from the pipeline spike (pt_BR-cadu-medium).
- No listening scores exist. The kit is ready for volunteers, and the results will be marked `EMULATOR`, `SAMPLE` or real according to CLAUDE.md rule 1 when they exist.
