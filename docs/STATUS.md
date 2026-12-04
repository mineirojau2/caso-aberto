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
| Measurements on a phone | partly done: three SELF_REPORTED repetitions of `standard_session_v1` on 2026-11-30 (build `8c2f76d`), imported. Memory, temperature and battery only; **no latency**, because no turn was answered. Latency and the rest of the protocol are still pending (the standard protocol asks for 3 repetitions, CLAUDE.md section 9, and a run with turns) | `docs/measurements/2026-11-30-xiaomi-220333ql-bench-import.md`, `docs/device_lab.md` |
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
| Real engine behind `GameEngine` (Pigeon or FFI, through `EngineBridge`) | **partly done** (branch `claude/game-real-engine`, PR not merged): Pigeon channel `game/pigeons/engine_api.dart`, `NativeGameEngine` in Dart, `NativeGameHost` in Kotlin running `dialogue-core` (`CaseSession`) with Boca through llama.cpp when the model file is on the phone and the control replies otherwise. The screen shows which one runs. Not done: confrontation, clues, microphone and speech (the native engine throws, so the screens show their error states), model download, learning. The case is the generated document for seed 3 (`case_seed3`, marker SYNTHETIC, ADR 0016); it is not yet a new case per match. | `game/test/engine/native_game_engine_test.dart`, `engine/dialogue-core/src/test/.../CaseSessionTest.kt`; on-phone run pending (needs the GGUF file and a device) |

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

## Phone case generator (PRs 85 and 87, Kotlin port of the Phase 3 generator)

Port of `training/caso_training/world/` (generator, verifier, solver, truth table, config) and of CPython's `random.Random` to `engine/dialogue-core/.../world/`. The output is CaseSpec 0.1 in the same JSON shape. The JSON Schema check of the Python verifier is not ported (the Kotlin generator builds the spec in memory).

| Item | State | Evidence |
| --- | --- | --- |
| MT19937 + CPython `randrange`, `randint`, `choice`, `sample`, `random` | done, checked against CPython output | `PyRandomTest` |
| Generator, same draw order as Python | done; 61 seeds give the same spec as Python (SYNTHETIC) | `WorldParityTest`, `engine/dialogue-core/src/test/resources/world/python_cases.json` (from `training/caso_training/world/export_parity.py`) |
| Verifier and solver | done; all 61 fixture cases pass | `WorldParityTest` |
| CaseDocument 0.1 built from a generated case, with questions and control replies | done, in PR 2 (stacked on PR 85) | `world/CaseDocumentBuilderTest` |
| New match generates a case from a fresh seed; the seed is in the briefing | done in code, PR 2; not compiled here (Android) | `game/android/.../NativeGameHost.kt`, CI `game` job |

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
| Mind, persona checker | `ReplyMind` still a placeholder (fixed act). `PersonaChecker` now uses the Kotlin `PersonaGuard` (out-of-role terms, AI product names, markup), JVM tests in `PersonaGuardTest.kt`. No room or time check on device yet: the sentence has no act or claim; `checkReply` in `dialogue-core` does that in the text loop | `ReplyMind`, `PersonaChecker`, `dialogue-core/Persona.kt` |
| Latency, memory and battery on the reference phones | **pending**: one batched device test, not run | |
| Live microphone conversation in the app | **pending**: needs streaming STT | |

Phase 5 is not part of this branch.

## Phase 5: first training run, v0 (SYNTHETIC)

Marker `SYNTHETIC`: teacher-generated data, so this is a pipeline result, not a result with real players. Accepted by the founder as the first version (v0) on 2026-12-03, with the known limits in the dataset card. Card: `docs/dataset_cards/SYNTHETIC_sft_v0.md`.

| Item | State | Evidence |
| --- | --- | --- |
| Merge of batches, with provenance, dedup and SFT output | done | `training_prep/merge_batches.py`, `training_prep/tests/test_merge_batches.py` |
| Dataset card generated from the manifest | done | `training_prep/make_dataset_card.py`, `docs/dataset_cards/SYNTHETIC_sft_v0.md` |
| Training run `SYNTHETIC_sft_v0_gpu_full` (Qwen2.5-0.5B-Instruct, 2 epochs, CUDA, 1,304 steps) | done; weights kept outside git | `models/SYNTHETIC_sft_v0_gpu_full/` on the PC |
| Held-out test loss, corrected measure (538 pairs) | epoch 1: 1.0255; epoch 2: 0.9961 (checkpoint kept) | `training_prep/eval_samples.py`, card |
| Test loss in `run.json` | **invalid**, not used: 3.5476 (epoch 1), 3.7750 (epoch 2), due to the scoring bug fixed in `to_chat_record` | `run.json` in the run folder |
| Samples (50 pairs, greedy decoding) | done; known limits listed | `samples.md` in the run folder |
| Tests of the training pipeline (no torch needed for these) | pass: 28 tests (`python3 -m unittest discover -s tests` in `training_prep/`) | `training_prep/tests/` |
| Tests of `distill_train` training loop and `eval_samples` | not in this PR: the training loop needs torch and a GPU | pending |

Known limits of v0 (from the card): answers repeat; some lines do not make sense; "Senhor" appears too often; in some cases the act (e.g. stay vague) is not followed. Fact check is lexical (rooms and times), not semantic.

Not in git on purpose: weights, checkpoints, the teacher model (GGUF), the batch files and the merged data.

## Phase 5: second GPU teacher batch (2026-12-03, SYNTHETIC)

- Batch `batch_001_seeds100248_20261203-180033`, teacher Q6_K (`bb5d59e`, Hugging Face), `pair_version` 0.14, seeds 100248 to 100500: 879 of 1000 accepted, 121 failed on all attempts. Card: `docs/dataset_cards/SYNTHETIC_batch_001_seeds100248.md`.
- Main filter cause: `ROOM_MISMATCH` (1836 rejections). Stats figures were given by the coordinator and are not yet checked against the file; founder acceptance is not recorded.
- Partial `lote_02` (seeds 100248 to 100470) was discarded and is not used.

## Distillation: 7B teacher to phone model (plan and first step, PR not merged)

Plan: `docs/plans/distill-7b-to-phone.md`. Everything runs on the founder's PC, with the local GPU. Nothing runs in the cloud.

| Item | State | Evidence |
| --- | --- | --- |
| Teacher choice (Qwen2.5-7B-Instruct GGUF Q6_K, Apache-2.0, approved 2026-12-02) | done | `docs/third_party.md`, plan |
| Screen for teacher answers to free questions (room, time, length, persona, duplicates) | done, tested (25 tests), CPU only | `training/caso_training/distill_screen/screen.py`, `training/tests/test_distill_screen.py` |
| Generator for free-question answers on the GPU | pending: not in the repository | |
| Export to GGUF and Q4_K_M quantisation | pending: not in the repository | |
| Path of the 7B model folder on the PC | pending: asked to the founder | |
## Free-question training screen (SAMPLE, next step after the v0 run)

Scope: the screen and the data pipeline only. No model is loaded and no training runs here.

| Item | State | Evidence |
| --- | --- | --- |
| Session logic: case reading, rule expectation (`choose_act`), phone checks (`check_reply`), fiscal, clock, TurnRecord and diagnostics files | done | `training/caso_training/free_dialogue/session.py`, `training/tests/test_free_dialogue.py` |
| Tkinter screen: Start button, elapsed and remaining time, free question, answer check, record | done (headless smoke test under Xvfb; not run on the PC) | `training/caso_training/free_dialogue/screen.py` |
| Answer source | the operator types or pastes the answer; no model in this step | |
| Vocative "senhor" check | **not included**: its rule lives in `eval_sft/eval_sft_validation.py` (project files, not in git), and the phone's `checkReply` does not check it | |

Start on the PC, from `training/` (needs `jsonschema==4.26.0` installed):

    python -m caso_training.free_dialogue.screen --case ..\engine\sample\src\main\assets\dialogue\case_seed3.json --minutes 30 --out-dir data\free_turns

Output (in `data/`, git-ignored): `free_turns_SAMPLE_seed00003_<stamp>.turns.jsonl` (TurnRecord 0.1) and `.diagnostics.jsonl` (issues, fiscal, must-say, words, accepted).

## Free-question screen: question types (after PR 86)

The first screen applied the case rule to every free question, so "Qual o seu nome?" was checked for a room and a time. The screen now asks for the question type first:

- **Pergunta de lugar ou horário**: the case rule applies (needs HH:MM), as before.
- **Pergunta sobre o caso, sem regra específica**: the answer must not name a room or a time.
- **Pergunta fora do caso**: no case rule; only the phone's empty, length and persona checks apply.

The fixed case file is unchanged. Tests: `training/tests/test_free_dialogue.py`.

## Automatic free-question training screen (SAMPLE, no typing)

`python -m caso_training.free_dialogue.auto_screen --minutes 30 --out-dir data/free_turns` opens a screen with two steps:

- **Gerar caso**: builds a case from a seed with the Mundo generator (`world/generator.py`), checks it with the verifier, shows every detail (culprit, crime, rooms, suspects, profiles, planned lies) and saves it as `data/free_turns/case_SYNTHETIC_seedNNNNN.json`. The fixed case file is not changed.
- **Treinar**: builds free questions about that case (three kinds, as on the typed screen), gives each one a candidate answer, runs the phone's checks, and writes both files to `data/free_turns` marked SAMPLE. The session clock (`--minutes`) caps the run; **Parar** stops it early.

Answers are **templates** in this version: the Boca model is not loaded. Every 4th answer is a deliberate wrong line (wrong room, wrong time, too long, persona break), labelled `template_probe:<defect>`, so the failing side of the checks runs too.

Measured on the build container, not on the PC (headless, no GUI timing):

- Default pace cap: 600 questions per minute (`--turns-per-minute`).
- Unpaced: about 56,000 questions per minute, which would write about 28 MB in 30 seconds, so the cap is the default.

Tests: `training/tests/test_free_auto.py`. The screen was smoke-tested under Xvfb on Python 3.12 (case generated, 30 turns written, timers updated), not on Windows.

## Automatic training: lore, varied questions, output folder (SAMPLE / SYNTHETIC)

- **Lore**: "Gerar caso" now writes a `lore` block next to the spec: pension history, each suspect's role, secret and declared motive, the night's timeline, the meetings the timeline records, and the crime. The lore only reads spec fields, so it cannot change who was where. The spec and the truth table are unchanged (a test checks this).
- **Questions**: wording is anchored in the case (pension name, era, each suspect's role). Non-place answers never name a room or a time; the length and persona probes are the only wrong answers for those kinds.
- **Output folder**: "Escolher pasta de saída" sets where the case and the turns are written.
- Rate, measured on the build container (not the PC): default cap 600 questions per minute; uncapped about 52,000 per minute.

Tests: `training/tests/test_free_auto.py`. The folder dialog was smoke-tested with the dialog stubbed under Xvfb.

## Automatic training: where files go, longer questions (SAMPLE)

- **Where files go**: the output folder is resolved to a full path when the screen opens and when "Escolher pasta de saída" is used. The label "Saída (caminho completo)" and the status line after "Gerar caso" and "Treinar" show it. Without a choice, the default is `data\free_turns` under the folder the command was started from.
- **Question length never discards a turn**: the 30-word limit applies only to the suspect's answer. Long questions (up to 50 words) are recorded even when the answer fails. A test checks this.
- **Questions**: longer, context-rich wording (the night, the pension, the detective's point of view). The bank has 246 questions for the sample case.

Tests: `training/tests/test_free_auto.py`.

## Automatic training: one marker, probe file, optional Boca answers (SAMPLE)

- **One marker**: the case and every turn file are `SAMPLE`.
- **Probe file**: the deliberate wrong answers go to `free_turns_SAMPLE_seedNNNNN_auto-STAMP.probes.jsonl` (+ `.probes.diagnostics.jsonl`). The training file (`.turns.jsonl`) has no probes.
- **Answer source**: template by default. `--answers model` (CLI) or the "Respostas do modelo Boca" checkbox uses the Boca model (`Qwen/Qwen2.5-0.5B-Instruct`, revision `7ae5576`, Apache-2.0). The same checks apply. An empty model reply falls back to the template line for that question; a model that fails to load stops the run with the reason.
- Measured on the build container, CPU (not the PC): model load about 15 s, about 1.15 s per answer, about 52 answers per minute. A 40 s run wrote 27 model answers, 23 accepted (SAMPLE, small sample).

Tests: `training/tests/test_free_auto.py`, with a scripted generator in place of the model.

## Automatic training: background run, trained checkpoint (SAMPLE)

- **Background run**: "Treinar" starts a worker thread (`free_dialogue/worker.py`). The window reads its messages on a timer, so it keeps responding while the model loads and answers.
- **Trained checkpoint**: the default model folder is `models/SYNTHETIC_sft_combined_split_v0/checkpoint_epoch_2` at the repository root (the folder named in the model card). A local folder is loaded as it is, with no revision. The screen shows the folder that answers. `--model-path` on the command line, or the folder picker on the screen, changes it.
- **Refusals**: the earlier refusal lines came from the untrained base model, not from the checkpoint. The checks still reject any refusal that names a persona break.
- Known from the model card (not checked here): the checkpoint uses the vocative "senhor" in 100% of sampled answers. The persona checks do not flag that.

Tests: `training/tests/test_free_worker.py`, `training/tests/test_free_auto.py`.

## Model loading: stop on a missing folder, main model as default (SAMPLE)

- **Default checkpoint**: `models/SYNTHETIC_sft_v0_gpu_full/checkpoint_epoch_2` at the repository root (the main model Wagner chose). It replaces the folder named in the earlier model card.
- **Missing folder**: `pasta do modelo não encontrada: <caminho>` stops the run, in the screen and on the command line (exit code 1). The loader never fetches a local path from Hugging Face. Only the pinned base model id can come from the hub.
- `models/` is not in git, so the default path exists only on the PC.

Tests: `training/tests/test_local_model.py`.

## Distillation step 2: GPU teacher generator and screen (PR not merged)

Runs only on the founder's PC, on the GPU. Nothing runs in the cloud.

| Item | State | Evidence |
| --- | --- | --- |
| Generator: approved Q6_K teacher on the GPU (llama-cpp-python, every layer on the GPU), text loop with retries and checks, then the screen | done, tested with a stand-in teacher; the 7B model has **not** run here | `training/caso_training/free_gen/generate.py`, `training/tests/test_free_gen.py` |
| Window to start the run (confirmation, folder checks, background thread) | done, not opened on the PC | `training/caso_training/free_gen/screen.py` |
| Real run on the PC GPU and its manifest | pending: founder runs it | |
| llama-cpp-python version on the PC | pending: record after the install | `docs/third_party.md` |

Commands for the founder's PC (PowerShell, from `training`):

```
$env:CMAKE_ARGS="-DGGML_CUDA=on"
uv pip install llama-cpp-python --no-cache
uv run python -m caso_training.free_gen.screen
uv run python -m caso_training.free_gen.generate --model-dir "C:\Users\ps3le\.gemini\antigravity\scratch\caso-aberto\wt-mc00zf-port\training\models" --start-seed 0 --cases 200 --out-dir ..\free_gen_runs\lote_01
```
