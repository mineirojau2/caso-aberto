# Spikes (Phase 1)

Short experiments, one per candidate in CLAUDE.md section 4.2. Each spike loads the candidate, runs the standard scenario on the reference devices and records the result with the bench. **Status of every row: not started.** No spike has run, because the reference devices are not connected and no model has been downloaded yet.

## Procedure for each spike

1. Confirm version, license and Portuguese (pt-BR) support at the official source. Record them in `docs/third_party.md`. Stop and ask the founder if the license is unclear.
2. Build a minimal app or test harness that loads the candidate and runs one fixed input (the same audio or text for every candidate).
3. Run `make bench` with the harness as the app under test, on the 8 GB device first, then the 4 GB device.
4. Record memory, latency per stage (STT final, Mente, Boca first phrase, TTS first sample) and temperature. Put the raw CSV in `bench/results/`, and the summary in `docs/experiments.md`.
5. Write a short ADR for the choice, or state that no candidate meets the target.

## Candidates

| Function | Candidate | Version | License (to confirm at source) | pt-BR | 8 GB device | 4 GB device |
| --- | --- | --- | --- | --- | --- | --- |
| Language model | llama.cpp (GGUF, NDK) | master `75bfc7de` (pinned) | MIT (LICENSE at source) | yes, Portuguese answer checked on the host (`engine/spike-llm`); device pending | host build only: 1 functional run, HOST timings (not device) | not started |
| Language model | LiteRT / MediaPipe LLM Inference | to fix | to confirm | to test | not started | not started |
| Language model | ONNX Runtime GenAI | to fix | to confirm | to test | not started | not started |
| Language model | MLC LLM | to fix | to confirm | to test | not started | not started |
| Speech recognition (streaming) | sherpa-onnx | to fix | to confirm | to test | not started | not started |
| Speech recognition | whisper.cpp (`engine/spike-stt`, pinned `19788774`) | MIT (LICENSE at source) | MIT, ggml-base multilingual | yes, host functional run passes (`engine/spike-stt`); device pending | host build only: 1 clip, HOST timings (not device) | not started |
| Voice activity | Silero VAD | to fix | to confirm | n/a | not started | not started |
| Speech synthesis | Kokoro-82M (pt-BR voices) | to fix | to confirm | to test | not started | not started |
| Speech synthesis | Piper pt-BR voices (`engine/spike-tts`, internal use only) | piper-tts 1.8.0 (GPL-3.0-or-later); voice `pt_BR-cadu-medium` (CC0 data) | GPL-3.0 runtime; internal use only, per the founder's decision of 2026-12-01 | yes, host run of one sentence passes (`engine/spike-tts`); intelligibility checked with the whisper spike (WER 0.000) | host only: HOST timings (not device) | not started |
| Speech synthesis, Android | Piper pt-BR cadu voice on the phone (`engine/spike-tts-android`, internal use only) | libpiper a95d40d (GPL-3.0-or-later), espeak-ng 212928b (GPL-3.0), ONNX Runtime 1.22.0 (MIT), voice `pt_BR-cadu-medium` (CC0 per card) | GPL-3.0 runtime; internal use only, per the founder's decision of 2026-12-01 | host: one sentence through the C API from the same pinned libpiper (HOST, 3.2 s of speech); CI builds the APK. Device check: pending the founder's test on the phone | device numbers: pending | in progress |
| Conversation pipeline, Android | First pipeline on one phone: speech (microphone or bundled clip) -> whisper base (pt) -> Qwen2.5-0.5B-Instruct Q4_K_M -> Piper pt_BR cadu (`engine/spike-pipeline-android`, internal use only). Native code reused from the three spikes through library modules (`engine/pipeline-*-native`), one `.so` per runtime | same components as the rows above (llama.cpp MIT, whisper.cpp MIT, libpiper GPL-3.0-or-later, espeak-ng GPL-3.0, ONNX Runtime MIT, Qwen Apache-2.0, voice CC0 per card) | GPL-3.0 runtime; internal use only | not run here: the APK builds in CI; the functional test is on the founder's phone | pending (memory with all three loaded: pending, not measured in this step) | in progress |

Base models for the micro-model (CLAUDE.md, section 4.2, last item) are chosen in Phase 5, not here.

## Blockers

- Reference devices: the Redmi is not connected to the PC yet, and the entry and top devices are not bought (`docs/device_lab.md`).
- The bench needs the app under test (`engine/sample` in bench mode). That app does not exist yet; it is the next step after this bench is approved.
