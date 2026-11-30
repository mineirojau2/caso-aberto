# ADR 0002: Choose the on-device runtimes by measurement on physical devices

**Status:** proposed, pending the founder's review and the first device measurements. No runtime is chosen yet.

**Context:** CLAUDE.md section 4.2 lists candidates for the language model (llama.cpp, LiteRT/MediaPipe, ONNX Runtime GenAI, MLC LLM), for streaming speech recognition (sherpa-onnx, whisper.cpp and others with pt-BR), for voice activity detection (Silero VAD or equivalent) and for Portuguese speech synthesis (Kokoro-82M, Piper pt-BR and others). Section 2.4 sets latency, memory, battery and quality targets for an 8 GB and a 4 GB device. Opinion about which runtime is faster is not enough.

**Decision:** each candidate gets a spike, measured with the bench (`bench/`) on each reference device, with the standard session protocol. The choice for each function is recorded in its own ADR, which cites the raw results in `docs/experiments.md`. Before a spike runs, its version, license and Portuguese support are checked at the source and written in `docs/third_party.md`. An unclear license stops the spike and goes to the founder (CLAUDE.md, rule 4).

**Consequences:**

- Phase 1 is not complete until the device runs exist. Until then the spike table in `docs/spikes.md` holds only the plan.
- The budget in `docs/budget.md` is a plan to test, not a result. It changes when the measurements change it.
- Where a target in section 2.4 looks unreachable on the 4 GB device, the report says so and proposes an adjusted target, as CLAUDE.md section 8 asks.
