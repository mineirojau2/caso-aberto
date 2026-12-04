# engine/orchestrator

Real-time voice orchestrator for CLAUDE.md section 5.6 and Phase 8. Pure Kotlin/JVM core. Its Android adapters live in `spike-pipeline-android` (package `dev.imaginarium.spike.pipeline.orchestration`), so this module has no Android dependency.

## Run the checks

```
cd engine
./gradlew :orchestrator:test :orchestrator:ktlintCheck :orchestrator:detekt
```

The JVM tests use virtual time (`runTest`). They check ordering, cancellation and counters. **They are not performance results.**

The emulator test (`OrchestratorEmulatorTest`, run by `.github/workflows/emulator.yml`) runs one turn on the real whisper, Qwen and Piper models on an x86_64 emulator. It proves wiring and output, not speed. Every line is marked EMULATOR.

## What is here

| File | What it does |
| --- | --- |
| `Contracts.kt` | Interfaces for Ear, Mind, Mouth, Checker, Voice, Player, UiSink |
| `SentenceSplitter.kt` | Token stream to sentences (Portuguese abbreviations handled) |
| `Anticipator.kt` | Speculative response from partial STT, hit rate and time saved |
| `DeviceProfile.kt` | RAM, temperature and battery to economy, standard or high |
| `Orchestrator.kt` | The streaming pipeline, barge-in and telemetry per turn |
| `Telemetry.kt` | Per-turn metrics and a CSV sink that requires the `EMULATOR`/`DEVICE` label |

Android adapters (in `spike-pipeline-android`):

| Adapter | Real component | Limitation |
| --- | --- | --- |
| `ClipEar` | whisper.cpp (`SttBridge`) | batch: one Final, no partials; a live microphone needs streaming STT |
| `ReplyMind` | none | placeholder: fixed act; the rule policy is Python (Phase 4) and the learned one is Phase 6 |
| `QwenMouth` | Qwen2.5-0.5B (`LlmBridge.nativeGenerateStream`) | streams tokens; the Phase 4 "Resposta:" label is not stripped in streaming mode |
| `PersonaChecker` | `dialogue-core` `PersonaGuard` (JVM-tested) | keeps the character in the fiction (out-of-role terms, AI product names, "ignore your instructions" lines) and refuses markup; sentence-only, so no room or time check here (`checkReply` in the dialogue loop does that) |
| `PiperVoice` | Piper pt_BR cadu (`TtsBridge`) | one quality, so SIMPLE and FULL are the same |
| `AudioTrackPlayer` | `Speaker` / AudioTrack | `stop()` cuts playback for barge-in |
| `AndroidDeviceSampler` | ActivityManager, battery intent | feeds the device profile |

Design: `docs/decisions/0013-orchestrator-streaming.md`.

## Not done yet

- Streaming STT (needed for partial hypotheses and anticipation on the real pipeline).
- Mind policy on device and the checker against the truth table.
- A live microphone conversation in the app.
- Thresholds in `ProfileConfig` and `OrchestratorConfig` are unmeasured placeholders. They have to be calibrated on the reference devices.
- Latency, memory and battery on phones: one batched device test, not run.
