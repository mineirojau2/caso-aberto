# engine/orchestrator

Real-time voice orchestrator for CLAUDE.md section 5.6 and Phase 8. Pure Kotlin, JVM tests, no Android dependency yet.

## Run the tests

```
cd engine
gradle :orchestrator:test
```

The tests use virtual time (`runTest`). They check ordering, cancellation and counters. **They are not performance results.** Anything measured here is `EMULATOR` and must be labelled that way (CLAUDE.md rule 1).

## What is here

| File | What it does |
| --- | --- |
| `Contracts.kt` | Interfaces for Ear, Mind, Mouth, Checker, Voice, Player, UiSink |
| `SentenceSplitter.kt` | Token stream to sentences (Portuguese abbreviations handled) |
| `Anticipator.kt` | Speculative response from partial STT, hit rate and time saved |
| `DeviceProfile.kt` | RAM, temperature and battery to economy, standard or high |
| `Orchestrator.kt` | The streaming pipeline, barge-in and telemetry per turn |
| `Telemetry.kt` | Per-turn metrics and a CSV sink that requires the `EMULATOR`/`DEVICE` label |

Design: `docs/decisions/0002-orchestrator-streaming.md`.

## Not done yet

- The Ear, Mind, Mouth and Voice modules this depends on are not in the repository, so the tests use fakes.
- No Android module, no Gradle wrapper (`engine/gradlew`), so `.github/workflows/engine.yml` still skips. Add it with the Android SDK work.
- Thresholds in `ProfileConfig` and `OrchestratorConfig` are unmeasured placeholders. They have to be calibrated on the reference devices (`docs/device_lab.md`).
- The phone measurements (perceived latency, memory, battery, temperature) are a single batched device test, not part of this PR.
