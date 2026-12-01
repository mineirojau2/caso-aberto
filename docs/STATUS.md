# Status

**Current phase:** 0 (foundation), in progress. Not yet approved by the founder.

## Phase 0 checklist (CLAUDE.md, section 8)

| Item | State | Evidence |
| --- | --- | --- |
| Folder structure (section 7) | done | this commit |
| Python project (`training/`) compiles, lints and tests | done in container | `pytest` output in the PR |
| Schemas of section 6, v0.1, with validation tests | done | `schemas/`, `training/tests/test_contracts.py` |
| `Makefile` with setup, lint, test, build-android, bench | done | `make help` |
| GitHub Actions for Python, Kotlin/C++ and Flutter | done (Kotlin and Flutter jobs skip until their projects exist) | `.github/workflows/` |
| `docs/` initial files | done | `docs/` |
| Android `engine/` (library + `sample`) compiles | **pending**: needs Android SDK, NDK and JDK 17 on the PC | |
| Flutter `game/` compiles | **pending**: needs Flutter stable on the PC | |
| C++ NDK "hello" called from Kotlin and Flutter | **pending**: needs NDK | |
| `sample` app runs on a physical device | **pending**: needs a physical Android device | |

## Phase 8 (orchestrator, CLAUDE.md section 8)

| Item | State | Evidence |
| --- | --- | --- |
| Streaming pipeline with queues and cancellation | done, JVM tests | `engine/orchestrator/`, `OrchestratorTest.kt` |
| Sentence-level TTS streaming (voice starts on the first sentence) | done, JVM test | `firstSentenceIsPlayedBeforeTheResponseIsFinished` (virtual time) |
| Barge-in (player speech stops the voice and is recorded) | done, JVM test | `playerSpeechStopsTheVoiceAndIsRecordedAsAnInterruption` |
| Anticipation with hit rate and time saved | done, JVM test | `anticipatedResponseIsReusedWhenTheIntentMatches` |
| Device profile by RAM, temperature and battery, economy mode | done, unit tests; thresholds are placeholders | `DeviceProfileTest.kt`, ADR 0002 |
| Latency on the reference phones (perceived, memory, battery) | **pending**: one batched device test, not yet run | |
| Ear, Mind, Mouth and Voice modules behind the interfaces | **pending**: not in this repository; the orchestrator runs against fakes | `Contracts.kt` |
| Android `sample` app with a voice conversation end to end | **pending**: needs the Ear, Mind, Mouth and Voice modules and an Android build | |

Phase 5 (distilled micro-model) is not part of this branch.

## Open decisions for the founder

- Branch for this phase: CLAUDE.md asks for `phase-0-foundation`. This work is on `claude/project-thread-jex82b` because the session is set up that way.
- `main` branch protection: not configured yet. Changing it needs the founder's approval (rule 10).
