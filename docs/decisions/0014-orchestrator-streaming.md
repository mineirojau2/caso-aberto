# ADR 0014: Real-time orchestrator (Phase 8)

**Status:** proposed, for founder review. Nothing here is measured on a device. The emulator run checks function only (EMULATOR).

**Decision:** the orchestrator is a pure Kotlin module (`engine/orchestrator`). Each stage runs in its own coroutine and talks through bounded channels:

- Text stage: Mind → Mouth tokens → sentence splitter → Checker → UI.
- Voice stage: one sentence at a time → Voice (PCM chunks).
- Player stage: PCM chunks → Player.

**Why:**

- **Sentence-level streaming.** Sentence N+1 is synthesized while sentence N plays, so voice starts on the first sentence. The mouth does not have to finish first.
- **Bounded channels.** A slow stage applies backpressure, so memory stays flat. Buffer sizes come from the device profile.
- **Cancellation is structural.** A new final utterance or a barge-in cancels the response job, and coroutine cancellation tears down all three stages. The player also gets `stop()` for the audio device, which cancellation alone does not guarantee.
- **Anticipation runs off the critical path.** A response is generated from a partial STT text once its intent has been stable for N partials. It is used only if the final intent matches; otherwise it is cancelled. Hit rate and time saved are counted (`AnticipationStats`).
- **Profiles.** RAM picks the starting profile. Temperature and battery can only lower it at once. A cool device steps back up one level at a time (hysteresis). Economy turns anticipation off and uses simple voice. Text is always shown.

**Consequences:**

- `Mind` gets two methods beyond `decide`: `commit` (records beliefs only once a response is taken) and `recordInterruption`. `decide(text, speculative = true)` must not change beliefs.
- The Checker's rejection is replaced by a fixed fallback sentence. Regenerating the sentence is left to the Mouth, a Phase 4/5 concern.
- Thresholds in `ProfileConfig` and `OrchestratorConfig` are placeholders. They must be calibrated on the reference devices in Phase 1 bench and in this phase's device test.
- Echo: `bargeInGraceMs` only ignores speech at the start of playback. Real echo cancellation has to come from the platform (Android `VOICE_COMMUNICATION` audio source). That is a device-side requirement, not something this module can prove.
- The orchestrator is pure JVM and depends only on the interfaces in `Contracts.kt`. The Android side is adapters in `spike-pipeline-android` (`dev.imaginarium.spike.pipeline.orchestration`): whisper for Ear, Qwen for Mouth, Piper for Voice, AudioTrack for Player. Mind is a placeholder and the checker is a persona stand-in (see the adapter docs).
- On the real pipeline, whisper is batch, so there are no partial hypotheses and anticipation stays idle. Token streaming from Qwen is implemented: `LlmBridge.nativeGenerateStream` calls back into Kotlin per token piece, and the splitter sends the first sentence to the voice before generation ends. A callback returning false stops llama.cpp, so cancellation (barge-in, new turn) stops decoding too. Streaming STT is still future work.

**Alternatives considered:**

- Run the whole response in one coroutine, with no channels. Rejected: the first sentence would wait for the whole mouth output, and TTS could not overlap with playback.
- Let the Mind speculate with state updates. Rejected: a wrong speculation would corrupt the player's beliefs.
