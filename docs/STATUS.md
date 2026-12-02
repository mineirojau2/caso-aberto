# Status

**Current phase:** 1 (measurement bench and runtime choice). PR #7 (bench and measurement plan) is merged into `main`. The no-USB path is on branch `phase-1-no-adb`, with its PR open to `main`, not merged.

Phase 1 is not finished. The founder cannot enable USB debugging, so the default path is the app's bench mode with a file export (ADR 0003). The device measurements, the spikes and the runtime ADRs are still pending.

## Phase 1 checklist (CLAUDE.md, section 8)

| Item | State | Evidence |
| --- | --- | --- |
| Bench in `bench/`: adb path (optional) and file import (default) | done (code); not run on a phone | `bench/caso_bench/` (`run`, `import`); `make bench-test` (21 tests pass) |
| `make bench` runs the adb path for real | done; fails with a clear message without a device | `make bench` |
| App bench mode: protocol checks, PSS, battery, temperature, export file | written, not compiled here (no Android SDK in the working container) | `engine/sample/src/main/kotlin/dev/imaginarium/sample/bench/`, unit tests in `engine/sample/src/test`; the CI `engine` job and the new `apk` job compile them on GitHub |
| Scenario shared by the app and the bench | done; a test checks that the app's asset equals the bench file | `bench/scenarios/standard_session_v1.json`, `engine/sample/src/main/assets/bench/` |
| Debug APK for hand installs | written; CI job `apk` produces the artifact | `.github/workflows/engine.yml` |
| Engine calls `BenchHooks` for latency | pending: the engine has no pipeline yet | `engine/sample` has no speech path |
| Measurements on a phone | pending: founder installs the APK and runs one valid VAD spike session (the spike alone, per the founder's change of 2026-12-01; the standard protocol still asks for 3 repetitions, CLAUDE.md section 9) | `docs/device_lab.md` |
| Spikes for each candidate | pending: plan only | `docs/spikes.md` |
| Runtime ADRs with real results | drafts with one-run spike evidence, none chosen: speech synthesis, speech recognition (misses the latency target), language model | ADR 0002 (proposed); `docs/decisions/0004`, `0005`, `0006` (proposed) |
| Memory and latency budget | plan, with one-run spike numbers beside the targets; memory not measured | `docs/budget.md` |

## Phase 9 (game UI), built ahead of the engine

| Item | State | Evidence |
| --- | --- | --- |
| Nine screens (CLAUDE.md phase 9) on a scripted engine behind `GameEngine` | done in container | `game/lib/screens/`, ADR 0002 |
| pt-BR, en, es strings; loading, empty and error states | done in container | `game/lib/l10n/*.arb` |
| `flutter analyze` and `flutter test` (31 game tests plus the engine bridge tests) | done in container | `game/test/` |
| Run on a device, screen reader pass, performance | **pending**: needs an Android device | `docs/demo.md` |
| Real engine behind `GameEngine` (Pigeon or FFI, through `EngineBridge`) | **partly done** (branch `claude/game-real-engine`, PR not merged): Pigeon channel `game/pigeons/engine_api.dart`, `NativeGameEngine` in Dart, `NativeGameHost` in Kotlin running `dialogue-core` (`CaseSession`) with Boca through llama.cpp when the model file is on the phone and the control replies otherwise. The screen shows which one runs. Not done: confrontation, clues, microphone and speech (the native engine throws, so the screens show their error states), model download, learning. The case is the SAMPLE document (`case_seed3`), not a generated case. | `game/test/engine/native_game_engine_test.dart`, `engine/dialogue-core/src/test/.../CaseSessionTest.kt`; on-phone run pending (needs the GGUF file and a device) |

## Pending from the founder

1. Install the debug APK from the `apk` job of the `engine` workflow (or build it) and open **Modo bancada**.
2. Run the standard session 3 times with the protocol, export each file and send them to the PC. The PC runs `python -m caso_bench import <files>`.
3. Confirm the `SELF_REPORTED` mark (ADR 0003 and the PR review).
4. Review the draft scenario in `bench/scenarios/standard_session_v1.json`.
5. Tell me whether the engine should start the latency hooks next, as the speech pipeline is still missing.

## Notes from Phase 1

- The bench uses only the Python standard library.
- The Kotlin code in the sample app was written without an Android toolchain in the working container. Its compile and unit tests run only in CI, so check the first CI run before trusting it.
- Model versions are not recorded yet. They must be added to the app's file before any real report.
- Raw output goes to `bench/results/` and is not committed.
- Emulator CI (`.github/workflows/emulator.yml`): the pipeline app (`engine/spike-pipeline-android`) runs `PipelineEmulatorTest` on an x86_64 emulator (API 34). Models are downloaded in the job, checked by sha256 and cached, never committed. Every result line is marked `EMULATOR`. These are functional checks, not measurements: no timing or memory number from the emulator is a result. The first run is pending on this PR; it has not been run yet.

## Game Android build (PR 56)

`game/android` moved to AGP 9.1.1 and Gradle 9.3.1 (the minimum Flutter 3.50.1 requires; the project was on AGP 8.11.1 and Gradle 8.14, and did not configure on `main`). The shared `engine/imaginarium` module now uses the common `LibraryExtension` and `kotlin {}` DSL, which works for both AGP 8.7 (engine build) and AGP 9 (game). Verified here: the debug APK builds with the Kotlin host and `dialogue-core`, with the llama.cpp CMake step left out locally because GitHub is not reachable from this container. The CI `android` job in `game.yml` runs the full build, including the native llama.cpp step.

AGP 9.1.1 works, but Flutter already warns that 9.3.1 will be required soon, and the llama bridge still applies KGP through `imaginarium`. Both are for a later migration.

## Phase 3 (Mundo), CLAUDE.md section 8

PR #40 (`claude/project-thread-urc3fn`), not merged. Details in `docs/world.md`.

| Item | State | Evidence |
| --- | --- | --- |
| Symbolic generator of CaseSpec from a seed (theft, sabotage, disappearance) | done | `training/caso_training/world/generator.py` |
| Verifier: schema, possible timeline, single culprit, solvability by discoverable clues | done | `world/verifier.py`, `world/solver.py` |
| Truth table and fiscal API | done | `world/truth.py`, `world/fiscal.py` |
| Difficulty control (suspects, false clues, lies) | done (ranges only; not calibrated with players) | `world/config.py` |
| Property-based and mutation tests | done, 45 tests pass | `training/tests/test_world_*.py` |
| 10,000-case batch, pass rate and failure reasons | done: FULL RUN, 10000 of 10000 passed, 0 failures | `training/reports/SYNTHETIC_world_batch_10000_FULL_RUN.md` |
| Pass rate of at least 95% | met, but by construction; the verifier is tested by mutations | same report |

Open for the founder: approve Fase 3 and decide whether the 100% pass rate needs a harder generator before Fase 4. Hypothesis (MPL-2.0) is a dev-only dependency; see `docs/third_party.md`.

## Phase 6: mind policy and simulated detectives

Status: implemented and tested on simulated games. Not on-device. The branch is `claude/project-thread-norlls`, with its PR to `main` open and not merged.

| Item | State | Evidence |
| --- | --- | --- |
| BeliefState tracker, accuracy test on simulated games with known truth | done | `training/tests/test_mind.py`, `training/caso_training/mind/belief.py` |
| Five simulated detective styles | done | `training/caso_training/mind/detectives.py` |
| Small policy network (DialogAct, emotion, intensity), JSON export | done | `training/caso_training/mind/policy.py`, `training/reports/SYNTHETIC_SAMPLE_policy_v0.1.json` |
| Offline RL loop with reward: not caught too early, case not impossible, target win rate | done | `training/caso_training/mind/rl.py`, `docs/decisions/0008-mind-policy-and-simulation.md` |
| Real run with fixed seeds, report | done on the stub case (first pass, SYNTHETIC_SAMPLE) and on generated cases (second pass, PR on `claude/project-thread-iuyv0h`) | `training/reports/SYNTHETIC_SAMPLE_phase6_report.md`, `training/reports/SYNTHETIC_SAMPLE_phase6gen_test_report.md`, ADR 0011 |
| Case from the Phase 3 generator | done: verified, bucketed by type and difficulty, disjoint train/val/test seeds | `training/caso_training/mind/cases.py` |
| Win rate per style near 0.5 | **not met**: learned mean 0.47 on the test pool, per-style spread 0.55 (agressivo 0.25, focado_horarios 0.80) | `SYNTHETIC_SAMPLE_phase6gen_test_report.md` |
| Style heads and style estimator (ADR 0014): spread falls to 0.24, but the mean falls to 0.42 on test, so the goal is not met | done (one test run, candidate only) | ADR 0014, `training/reports/heads_v4/` |
| Validation search for a smaller per-style spread (ADR 0013) | done: no candidate beat the current configuration on validation, so the test pool was not run again; see `training/reports/SYNTHETIC_SAMPLE_phase6gen_val_grid_v2.csv` | ADR 0013 (proposed) |
| On-device learning: Kotlin learner (`engine/mind-learner`, off by default), golden test against numpy, budgets and reset (ADR 0015) | done on the JVM, not in the app | `engine/mind-learner/src/test`, `training/tests/test_device_fixture.py` |
| On-device learning in the app, memory, time, battery on a phone | pending: needs a physical device and app wiring | |

Reproduce: `cd training && python -m caso_training.mind.evaluate --split test` (about 20 s on the container CPU). The stub-case run is in git history (before the stub was removed); its report is kept as SYNTHETIC_SAMPLE_phase6_report.md.

## Phase 4 checklist (CLAUDE.md section 8, see ADR 0009)

| Item | State | Evidence |
| --- | --- | --- |
| DialogAct schema (0.1) and rule-based Mente | done | `training/caso_training/dialogue/policy_rules.py`, tests in `training/tests/test_dialogue.py` |
| Boca v0 (Qwen2.5-0.5B-Instruct, chat format, structured prompt) | done in Python, fp32 on CPU; quantized runtime not compared | `dialogue/boca.py`, ADR 0009 |
| Text loop Mundo -> Mente -> Boca -> fiscal, TurnRecord per turn | done in Python | `dialogue/loop.py` |
| Automatic metrics (fidelity, persona, contradictions, length, latency) | done, lexical proxies only | `dialogue/metrics.py`, `training/reports/SAMPLE_phase4_*` |
| LLM judge (development only), validated by hand sample | **pending**: judge not built or run; hand sample not reviewed | `training/reports/SAMPLE_phase4_hand_review_pending.csv` |
| Text dialogue ported to Kotlin (`engine/dialogue-core`, JVM tests incl. parity with the Python control replies) | done: 8 tests pass in a standalone Gradle copy (the full engine build needs the Android SDK, not in this container) | `engine/dialogue-core/src/test` |
| Full case in text on the Android `sample` app (screen, on-phone Boca through llama.cpp, TurnRecord log) | written, **not built or run**: no Android SDK here; the APK job in CI builds it | `engine/sample/src/main/kotlin/dev/imaginarium/sample/dialogue/`, `engine/sample/src/main/cpp/` |
| Boca v0 on the phone (Qwen Q4_K_M file pushed by hand) | **pending**: needs the GGUF file on the phone and a run on the device | path: `Android/data/dev.imaginarium.sample/files/models/qwen2.5-0.5b-instruct-q4_k_m.gguf` |
| Device latency, memory, battery for Boca v0 | **pending**: no physical device run | |

## Phase 7: voice (in progress, PR not merged)

Branch `claude/project-thread-fh2rcu`. Decision record: `docs/decisions/0010-voice-prosody-and-listening-kit.md`.

| Item | State | Evidence |
| --- | --- | --- |
| `PolicyAction` to `ProsodySpec` mapping, deterministic, with clamping to the contract | done, tested | `training/caso_training/prosody.py`, `training/tests/test_prosody.py` |
| Numbers in configuration, validated by a schema | done | `training/configs/voice_phase7.json`, `schemas/voice_config.schema.json` |
| Per-character vocal tells, configurable and deterministic | done, tested | `training/configs/voice_phase7.json` (`characters`) |
| Sentence-level segment planning for streaming synthesis | done, tested | `prosody.plan_segments` |
| Listening kit: blinded plan, offline volunteer form (pt-BR), analysis against the private key | done, tested; form checked in headless Chromium with no network calls | `tools/listening_test/`, `training/caso_training/listening.py`, `training/tests/test_listening.py` |
| Piper adapter | written, **not run** against a voice model (the pipeline spike voice is not in the repository) | `tools/listening_test/piper_backend.py` |

Not done, and why:

- **No listening scores.** No volunteer has rated anything. The kit is ready to apply later.
- **No audio generated yet.** Needs the Piper voice file (`pt_BR-cadu-medium` from the spike), then `kit.py synthesize`.
- **Pitch is not rendered.** Piper has no pitch control. `pitch_shift` is in the spec and recorded in the manifest as not rendered. A method needs a decision.
- **Licences.** Piper and espeak-ng are GPL (see ADR 0004 and `docs/third_party.md`). Used internally only, as the founder decided on 2026-12-01. Nothing from Piper ships.
- **Optional emotion fine-tuning** (Phase 7, if time allows) is not started.

## Phase 2: recorder, question script and WER tooling (in progress, PR not merged)

Branch `claude/project-thread-ro9j8k`, based on `main`. Decision record: `docs/decisions/0012-stt-test-set-and-wer.md`.

| Item | State | Evidence |
| --- | --- | --- |
| 300-question pt-BR script, deterministic, names and places from the Phase 3 generator | done, tested | `tools/recorder/prompts/perguntas_pt_br_v1.json`, `training/caso_training/stt/script.py` |
| Recorder CLI: consent by version and hash, volunteer code, metadata, WAV checks, manifest | done, tested with generated WAV files | `tools/recorder/`, `training/caso_training/stt/recorder.py` |
| Live microphone capture (`record`) | written, **not run** (no microphone in the build container) | `tools/recorder/recorder.py` |
| WER evaluator: command-based engines, bootstrap intervals, paired difference to a same-size generic baseline | done, tested with a fake engine | `training/caso_training/stt/wer.py`, `evaluate.py`, `training/stt_eval/README.md` |
| WER numbers on real recordings | **pending**: no recordings yet | |
| STT latency on the bench | pending (needs device) | |

Next: recordings by the founder and volunteers (`tools/recorder`), then the first real WER run. Model choice stays with Phase 1 ADRs.

## Phase 8: real-time orchestrator (PR #52, not merged)

Code in `engine/orchestrator` (pure JVM) and adapters in `engine/spike-pipeline-android/.../orchestration`. Design: `docs/decisions/0013-orchestrator-streaming.md`.

| Item | State | Evidence |
| --- | --- | --- |
| Streaming pipeline with bounded queues and cancellation | done, JVM tests | `engine/orchestrator`, `OrchestratorTest.kt` |
| Sentence-level TTS (voice starts on the first sentence) | done on fakes (virtual time); on real models Qwen streams tokens, so the first sentence can reach the voice before generation ends (checked on the emulator, EMULATOR) | `firstSentenceIsPlayedBeforeTheResponseIsFinished`, `OrchestratorEmulatorTest` |
| Barge-in (player speech stops the voice, recorded as interruption) | done on fakes | `playerSpeechStopsTheVoiceAndIsRecordedAsAnInterruption` |
| Anticipation with hit rate and time saved | done on fakes; idle on the real pipeline (whisper is batch, no partials) | `anticipatedResponseIsReusedWhenTheIntentMatches` |
| Device profile by RAM, temperature and battery; economy mode | done, unit tests; thresholds are placeholders | `DeviceProfileTest.kt` |
| Adapters to whisper, Qwen, Piper and AudioTrack | written; compiled and run only in CI (no Android SDK in the working container) | `orchestration/Adapters.kt`, `NativeModels.kt` |
| One turn on the real models, on an x86_64 emulator (EMULATOR) | written; runs in the `emulator` workflow | `OrchestratorEmulatorTest.kt` |
| Mind, persona checker | placeholders: fixed act, persona terms only (no truth-table check on device) | `ReplyMind`, `PersonaChecker` |
| Latency, memory and battery on the reference phones | **pending**: one batched device test, not run | |
| Live microphone conversation in the app | **pending**: needs streaming STT | |

Phase 5 is not part of this branch.

## Phase 5: distilled micro-model (in progress, PR #50 not merged)

Branch `claude/project-thread-5zq7sn`, based on `main`. Nothing here is a result on the model: no dataset has been generated, no model has been trained, and no comparison has been run.

Teacher: **Qwen2.5-7B-Instruct, approved by the founder on 2026-12-01 and pinned** to commit `a09a35458c702b33eeacc393d103063234e8bc28` (code: `training/caso_training/data_gen/teacher.py`). OLMo 2 7B Instruct was dropped because its outputs carry the Gemma terms (`docs/third_party.md`).

| Item | State | Evidence |
| --- | --- | --- |
| Teacher licence (read at source), approval and pin | done: Apache 2.0, no output-use restriction; pinned | `docs/third_party.md` (Phase 5 sections) |
| Data pipeline: pairs (act + sheet + facts + history -> line), filters, fiscal and fact checks | done, tested; the `fixture` teacher runs in tests, the real teacher is pinned and its code path is tested with stubs only | `training/caso_training/data_gen/`, `training/tests/test_data_gen.py` |
| Dataset card template and SAMPLE card | done | `docs/dataset_cards/TEMPLATE.md`, `docs/dataset_cards/SAMPLE_phase5_pairs.md` |
| Fine-tuning scaffolding: SFT format, config validation, run plan (no training loop) | done, tested; training not implemented | `training/caso_training/distill/`, `training/tests/test_distill_export.py` |
| Export scaffolding: SHA-256 manifest | done, tested; no quantisation or GGUF conversion run | `training/caso_training/export/` |
| Throughput of the teacher on the founder's PC (CPU, transformers bf16, 4 threads) | measured once on 20 lines; the result file is on the PC and is **not committed** | |
| GPU path (llama.cpp, Q4_K_M GGUF pinned at `bb5d59e`) | blocked: the runtime fails at context creation (Windows error 0xc000001d); not used | `training/caso_training/data_gen/teacher.py` (`GgufTeacher`) |
| Real generated dataset | **pending**: the founder decides the size | |
| Fine-tuned micro-model, model card, comparison with Boca v0 and a same-size general model on the Phase 4 metrics, latency, memory, battery | **pending**: needs the dataset and training | |

Next step for the founder: decide the size of the first data run. At the measured CPU speed, generation is slow, so the size sets the time.
