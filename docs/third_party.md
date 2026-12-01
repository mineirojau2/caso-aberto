# Third-party components

Every model, library, voice and dataset must be listed here with source, version, license and commercial-use permission (CLAUDE.md rule 4). If a license is unclear, stop and ask the founder first.

| Component | Role | Version | Source | License | Commercial use | Status |
| --- | --- | --- | --- | --- | --- | --- |
| jsonschema | schema validation (training) | 4.26.0 | PyPI | MIT | yes | in use |
| Qwen2.5-0.5B-Instruct, transformers weights (`Qwen/Qwen2.5-0.5B-Instruct`) | Boca v0 baseline, Phase 4 (dev only, not in the app) | commit `7ae557604adf67be50417f59c2c2f167def9a775` (checked 2026-12-01) | https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct | Apache-2.0 (model card metadata; check the repo LICENSE before release) | yes, to confirm in the model card before release | in use, training run only |
| torch (CPU build) | runs Boca v0 in the Phase 4 SAMPLE run (optional, not in `pyproject.toml`) | 2.15.0+cpu | https://download.pytorch.org/whl/cpu | BSD-3-Clause | yes | in use, optional |
| transformers | runs Boca v0 in the Phase 4 SAMPLE run (optional, not in `pyproject.toml`) | 4.57.1 | PyPI | Apache-2.0 | yes | in use, optional |
| accelerate | installed with transformers in the Phase 4 env, not imported by the code | 1.10.1 | PyPI | Apache-2.0 | yes | installed, not used directly |
| pytest | tests (training) | 9.1.1 | PyPI | MIT | yes | in use |
| ruff | lint (training) | 0.8.6 | PyPI | MIT | yes | in use |
| mypy | type check (training) | 1.13.0 | PyPI | MIT | yes | in use |
| numpy | numeric core of the Phase 6 policy and simulation (training) | 2.2.6 | PyPI | BSD-3-Clause (plus bundled permissive components, see its LICENSE) | yes | in use (added in Phase 6) |
| androidx.core | FileProvider for sharing the bench file (sample app) | 1.13.1 | Google Maven | Apache-2.0 (to confirm at source) | yes (to confirm) | in use |
| junit | unit tests (engine, sample; not shipped) | 4.13.2 | Maven Central | EPL-1.0 (to confirm at source) | yes, tests only | in use |
| androidx.test (runner 1.6.2, core 1.6.1, ext junit 1.2.1) | instrumented test of the pipeline app, emulator CI only (not shipped) | as listed | Google Maven | Apache-2.0 (to confirm at source) | yes (to confirm), tests only | in use (CI) |
| Silero VAD (model `silero_vad.onnx`, sha256 f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31) | voice activity detection (spike-vad, Phase 1) | v5 | https://github.com/snakers4/silero-vad (file `src/silero_vad/data/silero_vad.onnx`) | MIT, Copyright (c) 2020-present Silero Team (license text bundled as `engine/spike-vad/src/main/assets/silero_vad.LICENSE.txt`) | yes | in spike, not shipped |
| com.microsoft.onnxruntime:onnxruntime-android | ONNX inference for the VAD spike | 1.19.2 | Maven Central (source of record; the GitHub repo may be unavailable) | MIT (declared in the POM `licenses` block, https://opensource.org/licenses/MIT) | yes | in spike, not shipped |
| hypothesis | property-based tests (training, dev only, not shipped) | 6.135.26 | PyPI | MPL-2.0 (file-level copyleft; not shipped in the app) | yes | in use (Fase 3) |

| llama.cpp (`ggml-org/llama.cpp`) | LLM runtime candidate (Phase 1 spike, not tested) | master on 2026-12-01 (not pinned) | https://github.com/ggml-org/llama.cpp | MIT, Copyright 2023-2026 ggml authors (LICENSE file at source) | yes | candidate, not in use |
| MediaPipe (`google-ai-edge/mediapipe`) | LLM runtime candidate (LLM Inference API; the guide now points to LiteRT-LM, whose license is still to confirm) | master on 2026-12-01 (not pinned) | https://github.com/google-ai-edge/mediapipe | Apache-2.0 (LICENSE file at source) | yes | candidate, not in use |
| MLC LLM (`mlc-ai/mlc-llm`) | LLM runtime candidate (not tested) | main on 2026-12-01 (not pinned) | https://github.com/mlc-ai/mlc-llm | Apache-2.0 (LICENSE file at source) | yes | candidate, not in use |
| ONNX Runtime GenAI (`microsoft/onnxruntime-genai`) | LLM runtime candidate | not verified | https://github.com/microsoft/onnxruntime-genai | NOT CONFIRMED: the LICENSE path returned 404 on main; check the source before any use | to confirm | candidate, not in use |
| sherpa-onnx (`k2-fsa/sherpa-onnx`) | STT candidate (streaming, pt-BR support to test) | master on 2026-12-01 (not pinned) | https://github.com/k2-fsa/sherpa-onnx | Apache-2.0 (LICENSE file at source) | yes | candidate, not in use |
| whisper.cpp (`ggml-org/whisper.cpp`) | STT candidate (not tested) | master on 2026-12-01 (not pinned) | https://github.com/ggml-org/whisper.cpp | MIT, Copyright 2023-2026 ggml authors (LICENSE file at source). Whisper model weights: license to confirm in the model card before use | yes (code); to confirm for weights | candidate, not in use |
| Kokoro-82M (`hexgrad/Kokoro-82M`) | TTS candidate (pt-BR voice support to test) | model card on 2026-12-01 (not pinned) | https://huggingface.co/hexgrad/Kokoro-82M | Apache-2.0 (model card metadata) | yes (the model card says Apache-licensed weights); check the voice files used | candidate, not in use |
| Piper (`rhasspy/piper`) | TTS candidate (pt-BR voices to test) | master on 2026-12-01 (not pinned) | https://github.com/rhasspy/piper | MIT, Copyright 2022 Michael Hansen (LICENSE file at source). Voices (`rhasspy/piper-voices`) declare MIT at the repo level, but each voice's card must be checked before use | yes (code); to confirm per voice | candidate, not in use |

| Whisper model weights (`ggerganov/whisper.cpp` and OpenAI Whisper) | STT model candidate (approved by the founder, not tested) | model card as of 2026-12-01 (not pinned) | https://huggingface.co/ggerganov/whisper.cpp ; https://github.com/openai/whisper | MIT (model card metadata; OpenAI Whisper LICENSE is MIT, Copyright 2022 OpenAI) | yes | candidate, not in use |
| Piper pt_BR voice `cadu` (medium), `rhasspy/piper-voices` | TTS voice candidate (not tested) | medium, as of 2026-12-01 | https://huggingface.co/rhasspy/piper-voices/tree/main/pt/pt_BR/cadu/medium | Dataset CC0 (OHF-Voice voice-datasets); base model `rdh` CC0, per the voice MODEL_CARD | yes | candidate, not in use |
| Piper pt_BR voice `faber` (medium) | TTS voice candidate (not tested) | medium, as of 2026-12-01 | https://huggingface.co/rhasspy/piper-voices/tree/main/pt/pt_BR/faber/medium | Dataset CC0 (OHF-Voice); base model `hifi_tts_92` built on Hi-Fi TTS (SLR109), CC BY 4.0 (attribution required), per the voice MODEL_CARD and openslr.org/109 | yes, with attribution to Hi-Fi TTS | candidate, not in use |
| Piper pt_BR voice `jeff` (medium) | TTS voice candidate (not tested) | medium, as of 2026-12-01 | https://huggingface.co/rhasspy/piper-voices/tree/main/pt/pt_BR/jeff/medium | Dataset CC0 (OHF-Voice); base model `rdh` CC0, per the voice MODEL_CARD | yes | candidate, not in use |
| Piper pt_BR voice `edresson` (low) | TTS voice (not for commercial use) | low, as of 2026-12-01 | https://huggingface.co/rhasspy/piper-voices/tree/main/pt/pt_BR/edresson/low | NOT FOR COMMERCIAL USE: the base model is the en_US `ryan` voice, trained on RyanSpeech under CC BY-NC-SA 4.0 (NonCommercial). The card's CC BY 4.0 dataset licence does not remove that. Conflict stated to the founder; do not use commercially | no | blocked, not in use |

Candidates for Phase 1 (LLM runtime, STT, TTS) are not listed yet because nothing has been tested. No STT is registered: none may be used until its license is recorded here.

## TTS runtime: Piper and espeak-ng (decision needed before any TTS use)

Checked at source on 2026-12-01:

| Component | Role | Version | Source | License | Commercial use | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Piper (current, `OHF-Voice/piper1-gpl`) | TTS runtime candidate | main on 2026-12-01 (not pinned) | https://github.com/OHF-Voice/piper1-gpl | GPL-3.0 (COPYING file at source). The project embeds espeak-ng for phonemisation | conflict: GPL-3.0 may require the app to be GPL if it links Piper | blocked, decision needed |
| Piper (older, `rhasspy/piper`) | earlier TTS runtime | archived | https://github.com/rhasspy/piper | MIT, Copyright 2022 Michael Hansen (LICENSE file). Development has moved to `OHF-Voice/piper1-gpl` | yes for the old code only | not used |
| espeak-ng (`espeak-ng/espeak-ng`) | phonemiser linked by Piper | main on 2026-12-01 | https://github.com/espeak-ng/espeak-ng | GPL-3.0 (COPYING file at source) | conflict, same as Piper | blocked, decision needed |
| Piper pt_BR voices `cadu`, `jeff`, `faber` | voices for the runtime above | medium | https://huggingface.co/rhasspy/piper-voices | see the voice rows in the table above (CC0; `faber` needs Hi-Fi TTS attribution). The licence of the voice does not change the GPL-3.0 runtime | see runtime | blocked with the runtime |
| Piper pt_BR voice `edresson` | voice | low | https://huggingface.co/rhasspy/piper-voices | NOT FOR COMMERCIAL USE (ryan base, CC BY-NC-SA 4.0). Blocked by the founder | no | blocked |

Question for the founder: the TTS runtime is GPL-3.0 through espeak-ng. Options are to accept GPL-3.0 for the app (the app would then need to be GPL), to find a TTS runtime with a permissive licence (for example Kokoro, which is Apache-2.0, with its own phonemiser, to be checked), or to keep Piper for research only. No TTS spike runs until this is decided.

## Permissive TTS search: Kokoro-82M (checked 2026-12-01)

| Component | Role | Version | Source | License | Commercial use | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Kokoro-82M weights (`hexgrad/Kokoro-82M`) | TTS model candidate | v1.0 (model card, not pinned) | https://huggingface.co/hexgrad/Kokoro-82M | Apache-2.0 (model card metadata) | yes | candidate, pt-BR blocked (see below) |
| kokoro package (`hexgrad/kokoro`) | TTS library | main on 2026-12-01 (not pinned) | https://github.com/hexgrad/kokoro | Apache-2.0 (LICENSE file at source) | yes | candidate |
| misaki (`hexgrad/misaki`) | G2P library used by kokoro for English | main on 2026-12-01 (not pinned) | https://github.com/hexgrad/misaki | Apache-2.0 (LICENSE file at source) | yes | candidate |

Brazilian Portuguese (`pt-br`) is supported by the voices in `VOICES.md`, but its G2P is **espeak-ng** (`EspeakG2P`, language `pt-br`, in `kokoro/pipeline.py`). espeak-ng is GPL-3.0, the same conflict as Piper. So Kokoro's pt-BR path is **blocked** for a closed commercial app until a non-GPL G2P for Portuguese is found or the founder accepts GPL-3.0. English paths use misaki (Apache-2.0), but the English voices are not the goal here.

## Own pt-BR voice: data and model candidates (checked 2026-12-01, see docs/tts_pt_voice_plan.md)

| Component | Role | Version | Source | License | Commercial use | Status |
| --- | --- | --- | --- | --- | --- | --- |
| OHF-Voice / Nabu Casa `voice-datasets` | training data (pt-BR hours to measure) | master on 2026-12-01 (not pinned) | https://github.com/OHF-Voice/voice-datasets | CC0 1.0 (README at source: "licensed under CC0 (public domain)") | yes | candidate data, approved only after the plan is approved |
| Common Voice (Mozilla) | training data candidate | current dataset terms (Mozilla Data Collective) | https://datacollective.mozillafoundation.org | NOT CONFIRMED: since October 2025 the datasets are distributed only via Mozilla Data Collective under its own terms; the terms page was not readable from this session | to confirm | candidate, not in use |
| VITS (`jaywalnut310/vits`) | TTS model architecture candidate | master on 2026-12-01 (not pinned) | https://github.com/jaywalnut310/vits | MIT, Copyright (c) 2021 Jaehyeon Kim (LICENSE file at source) | yes | candidate, not in use |
| Matcha-TTS (`shivammehta25/Matcha-TTS`) | TTS model architecture candidate | master on 2026-12-01 (not pinned) | https://github.com/shivammehta25/Matcha-TTS | MIT, Copyright (c) 2023 Shivam Mehta (LICENSE file at source) | yes | candidate, not in use |

## Phase 1 spike: speech recognition and test audio (host only)

| Component | Role | Version | Source | License | Commercial use | Status |
| --- | --- | --- | --- | --- | --- | --- |
| whisper.cpp (`ggml-org/whisper.cpp`), pinned | STT runtime, spike `engine/spike-stt` | commit `197887742188b0ca0368e350b6815e57a80e1375` (master, 2026-12-01) | https://github.com/ggml-org/whisper.cpp | MIT (LICENSE file at source, checked 2026-12-01) | yes | spike, host build only, not in the app |
| Whisper multilingual model `ggml-base.bin` (`ggerganov/whisper.cpp`) | STT model for the spike | sha256 `60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe` (matches the LFS oid) | https://huggingface.co/ggerganov/whisper.cpp | MIT (model card metadata `license: mit`); OpenAI Whisper code is MIT | yes, to confirm in the model card before release | spike, not in the app |
| piper-tts 1.8.0 (PyPI), used only to generate the test clip | internal test-fixture generator, not part of the app | 1.8.0 | https://pypi.org/project/piper-tts/ | GPL-3.0-or-later (package metadata). Internal use only, per the founder's decision of 2026-12-01 | no for release; internal tests only | internal only |
| Test clip `engine/spike-stt/fixtures/ref_pt_01.wav` | pt-BR test audio, 4.2 s, 16 kHz mono | generated with Piper and voice `pt_BR-cadu-medium` (CC0 per the voice card) | https://huggingface.co/rhasspy/piper-voices | the audio is generated output of the internal Piper tool; the voice data is CC0 | internal tests only until the Piper decision is revisited | internal only |

## Phase 1 spikes: runtimes and models in use (host builds only)

| Component | Role | Version | Source | License | Commercial use | Status |
| --- | --- | --- | --- | --- | --- | --- |
| llama.cpp (`ggml-org/llama.cpp`), pinned | LLM runtime, spike `engine/spike-llm` | commit `75bfc7de2e3ef91254aae7dac51a382465b66e76` (master, 2026-12-01) | https://github.com/ggml-org/llama.cpp | MIT, Copyright (c) 2023-2026 The ggml authors (LICENSE file at source, checked 2026-12-01) | yes | spike, host build only, not in the app |
| Qwen2.5-0.5B-Instruct, GGUF Q4_K_M (`Qwen/Qwen2.5-0.5B-Instruct-GGUF`, file `qwen2.5-0.5b-instruct-q4_k_m.gguf`) | LLM model for the spike | repo commit `9217f5db79a29953eb74d5343926648285ec7e67`; sha256 `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db` | https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF | Apache-2.0 (model card metadata `license: apache-2.0`; check the repo LICENSE before release) | yes, to confirm in the model card before release | spike, not in the app |

## Founder decision on Piper (2026-12-01): internal use only

The founder decided to use Piper (`OHF-Voice/piper1-gpl`, GPL-3.0, with espeak-ng GPL-3.0 for phonemisation) for now, **for internal use and tests only**. Conditions:

- The APK is not distributed outside the founder's own device: no Play Store build, no release, no external tester, and no commercial use while these conditions hold.
- The licence position (GPL-3.0 for the runtime and espeak-ng, and the per-voice terms for `cadu`, `jeff`, `faber`) must be reviewed before any commercial use or release.
- The own-voice path (`docs/tts_pt_voice_plan.md`) is on hold and is not being started.
- `edresson` stays blocked (CC BY-NC-SA via the `ryan` base, non-commercial).

## Android Piper spike (internal use only, `engine/spike-tts-android`)

Added with the Android Piper spike. Everything here is in the debug APK for the founder's own device, under the decision above. Each row was checked at its source as noted.

| Component | Use | Version or revision | Source | Licence (checked at source) | Commercial use | Status |
| ---- | ---- | ---- | ---- | ---- | ---- | ---- |
| Piper runtime, libpiper (`OHF-Voice/piper1-gpl`) | TTS runtime in the APK, through a JNI bridge | commit `a95d40da48580e4052988dd1cdc87e6873ec6c8c` (2026-11-30), piper 1.8.0 | https://github.com/OHF-Voice/piper1-gpl | GPL-3.0 (COPYING at source; `setup.py` gives `GPL-3.0-or-later`) | no, until the licence is reviewed (founder decision above) | internal only |
| espeak-ng | phonemiser, linked into libpiper | commit `212928b394a96e8fd2096616bfd54e17845c48f6` (2025-03-22), fetched by libpiper | https://github.com/espeak-ng/espeak-ng | GPL-3.0 (COPYING at source) | same as above | internal only |
| espeak-ng-data (compiled for the build host, shipped as APK assets) | phonemiser data (phontab, phondata, intonations, dictionaries) | same as espeak-ng | built by `engine/spike-tts-android/src/main/cpp/CMakeLists.txt` from the same source | GPL-3.0 with espeak-ng; per-file licences were not re-checked | same as above | internal only |
| open_jtalk (`tsukumijima/open_jtalk`) | Japanese frontend, compiled into libpiper; not used for pt-BR | commit `4a1ef70897689d2ee6b8f9be35454a3a4b15b289` | https://github.com/tsukumijima/open_jtalk | BSD-style with redistribution conditions (COPYING at source) | to check before any release | internal only, not used |
| ONNX Runtime Android 1.22.0 | inference runtime for Piper; `libonnxruntime.so` is in the APK | 1.22.0 | Maven `com.microsoft.onnxruntime:onnxruntime-android` (AAR sha256 `04a4617a9c797cf49225595e45b5546081cb34c86ac817581141577d3b7dbfe2`, computed from the download; Maven's `.sha1` file returned 404 here, so no published hash was compared); headers from NuGet `microsoft.ml.onnxruntime` 1.22.0 (sha256 `d571e63a2329baacb713f441e65ad75284de354db6e1ac435fe4bebbb417986a`, the same hash libpiper pins) | MIT (LICENSE in the NuGet package) | yes | internal only |
| Piper voice `pt_BR-cadu-medium` | voice model, downloaded by the app on first use (not in the APK) | revision `a2a2ad2739cb8a08e4fca97d6d08cd635d8333b7`; model sha256 `d5a662e3f606d5a49dd29ba9ce90c304ae45dd9543f8b0c773bcb0de282499de`; config sha256 `28c27ae86debf5e304176c5be533bbb3a483e456f42272eeb7dbfede48dae741` | https://huggingface.co/rhasspy/piper-voices (pt/pt_BR/cadu/medium) | MODEL_CARD: dataset CC0, base model `rdh` CC0. **Mismatch to review:** the repo's YAML header says `license: mit`; the model card is followed here | yes, per the model card; confirm the mismatch before release | internal only |

Notes:
- The APK bundles GPL-3.0 code and must not leave the founder's device (see the decision above).
- The libpiper source is patched at fetch time by `engine/spike-tts-android/src/main/cpp/cmake/patch_piper.cmake` (toolchain forwarding and two path fixes). The patch does not change the licence of the code.

## Portuguese (pt-BR) voice candidates, search of 2026-12-01

Checked at source for the search requested in the project thread. Nothing here is in use. A row marked UNCLEAR needs the founder's decision before any use (CLAUDE.md rule 4). Models already covered above (Piper, Kokoro, MMS, XTTS, Common Voice, the Piper pt-BR voices) are not repeated.

| Component | Role | Version | Source | License | Commercial use | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Chatterbox Multilingual (`ResembleAI/chatterbox`) | TTS model candidate, Portuguese (pt) in the language list; about 500M parameters, not checked on device | Multilingual V3, not pinned | https://github.com/resemble-ai/chatterbox ; https://huggingface.co/ResembleAI/chatterbox | MIT for the code (LICENSE, Copyright 2025 Resemble AI) and MIT for the weights (model card metadata). Training data: the card says only "Trained on 0.5M hours of cleaned data", with no source and no data licence. Generated audio carries a built-in watermark (README). Llama 3 is credited with no licence stated | yes for code and weights (MIT). Training-data licence NOT established: the sources are unnamed | candidate, not in use; training-data licence is an open question for the founder |
| Chatterbox pt-BR fine-tune (`ResembleAI/Chatterbox-Multilingual-pt-br`) | TTS fine-tune candidate, pt-BR, from `ResembleAI/chatterbox` (0.5B, checkpoint about 2.1 GB, float32) | not pinned | https://huggingface.co/ResembleAI/Chatterbox-Multilingual-pt-br | model card metadata says MIT; the page has no licence text of its own. Base is MIT. Its training data is not named | yes per the MIT metadata. Training-data licence NOT established, same as the base | candidate, not in use; training-data licence is an open question for the founder |
| Orpheus multilingual research release (`canopylabs`) | TTS candidate | 3B | https://huggingface.co/canopylabs/3b-de-ft-research_release | Model metadata says apache-2.0, but the repo is gated, the name says "research", and the full terms could not be read. Portuguese is not in the collection (de, fr, es/it, hi, ko, zh) | to confirm | excluded: no pt-BR model |
| MBROLA Brazilian Portuguese voices br2 and br3 (br1 and br4 not read) | TTS voice candidate, pt-BR | 2.021 (Debian packaging) | https://tracker.debian.org/pkg/mbrola-br3 ; https://intervox.nce.ufrj.br/~antonio2/Mbrola_Tools/br2/br2.txt | MBROLA database licence: permission to use "with and only with the Mbrola program"; the database may not be sold or incorporated into a product that is sold without permission from the database owner; free copies allowed. Debian lists it in non-free. The Debian copyright file names an AF1 section, so the text must be checked against the upstream license.txt | NO: not clearly permitted | blocked for commercial use; internal tests only if the founder allows |
| Gradium `phonon-40m-pt` (`gradium/phonon-40m-pt`) | TTS model, pt-BR, 40M parameters (50.5M on the sidebar) | not pinned | https://huggingface.co/gradium/phonon-40m-pt | CC BY-NC 4.0 for weights, tokenizer and voices (gated). The runtime is MIT OR Apache-2.0. The base is Pocket TTS and Mimi (Kyutai) | no | excluded: non-commercial |
| F5-TTS pt-BR (`firstpixel`, base `SWivid/F5-TTS`) | TTS fine-tune candidate, pt-BR | not checked | https://huggingface.co/SWivid/F5-TTS | cc-by-nc-4.0 on the base model and on the pt-BR card (per a third-party mirror). The pt-BR card itself was not reached. Training data includes Emilia and Common Voice | no | excluded: non-commercial |
| OmniVoice-brpt (`edwixx/omnivoice-brpt-tts`) | TTS fine-tune candidate, pt-BR, from `k2-fsa/OmniVoice` (finetuned from Qwen/Qwen3-0.6B-Base) | not stated | https://huggingface.co/edwixx/omnivoice-brpt-tts ; base https://huggingface.co/k2-fsa/OmniVoice | CONFLICT: the card declares Apache-2.0 to match upstream, but the upstream OmniVoice page says its code is Apache 2.0 and its pre-trained model is CC-BY-NC "due to constraints from its training data (e.g., Emilia)". A fine-tune of those weights would inherit the non-commercial terms. Its own dataset `edwixx/brazilian-portuguese-TTS` (35,699 rows, audiobook speech) could not be read, so its licence is unknown. Gated | NO, pending founder decision: base weights are non-commercial | blocked; do not use commercially until the founder decides |
| Rápido TTS (`edwixx/rapido-tts`) | TTS model, pt-BR, trained from scratch, 21M parameters, 42 MB checkpoint, 48 kHz | not pinned | https://huggingface.co/edwixx/rapido-tts | Apache-2.0 declared (metadata and License section). Frozen decoder: VoxCPM2 AudioVAE (OpenBMB, Apache 2.0). Training data is not named on the card, so its licence cannot be checked. Not gated | yes for the declared licence. Training-data licence NOT established | candidate, not in use; training-data source is an open question for the founder |

## Phase 5 teacher candidates (for generated training data, CLAUDE.md rule 3; checked 2026-12-01)

No teacher is approved yet. No data has been generated. Each row must be confirmed at its source before use. Search snippets are not a licence reading.

| Component | Role | Version | Source | License | Use of outputs to train another model | Commercial use | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OLMo 2 7B Instruct (`allenai/OLMo-2-1124-7B-Instruct`) | teacher candidate, recommended | not pinned (to pin at commit) | https://huggingface.co/allenai/OLMo-2-1124-7B-Instruct | Apache-2.0 per search snippet of the model card (LICENSE file and card to confirm at source) | not found in the snippets; to confirm in the card or the LICENSE | to confirm | candidate, recommended, not approved |
| Qwen2.5-7B-Instruct (`Qwen/Qwen2.5-7B-Instruct`) | teacher candidate | not pinned | https://huggingface.co/Qwen/Qwen2.5-7B-Instruct | Apache-2.0 per model card metadata (to confirm at source; the 72B model uses a separate Qwen licence) | not confirmed for 7B; the Qwen org's informal answer in HF discussion 18 concerns the 72B licence and asks for a "Built with Qwen" or "Improved using Qwen" notice | yes, to confirm | candidate, not approved |
| Qwen2.5-72B-Instruct | teacher candidate, not recommended | not pinned | https://huggingface.co/Qwen/Qwen2.5-72B-Instruct | Qwen licence (not Apache). Its clause on outputs used to create, train or improve a distributed AI model requires a "Built with Qwen" or "Improved using Qwen" notice (quoted from the licence text as cited in HF discussion 18; read at source before any use) | yes, with notice, per the cited clause | to confirm | not approved; too much licence friction |
| Llama 3.1 (`meta-llama/Llama-3.1-8B-Instruct`) | teacher candidate, not recommended | not pinned | https://www.llama.com/llama3_1/license/ | Llama 3.1 Community License. Its terms on using outputs to improve other models carry naming and notice requirements (to read at source) | to read at source; not used without review | yes below the MAU limit, to confirm | not approved |
| Mistral Small 3 (`mistralai/Mistral-Small-3.1-24B-Instruct-2503`) | teacher candidate (size may be too large for the founder's machine) | not pinned | https://mistral.ai/news/mistral-small-3-1 | Apache-2.0 per the Mistral release (to confirm at the model card) | not found; to confirm | to confirm | candidate, not approved |

Recommendation (for the founder's decision, not yet approved): OLMo 2 7B Instruct, because it is documented as fully open and its licence is the most permissive among these. The founder must confirm the licence and the output terms at source, pin the commit, and approve it before any data is generated. Until then, `make_teacher` refuses every model except the `fixture`, which is a pipeline test and not a model.

## Phase 5 teacher re-check (2026-12-01, after the founder's approval of OLMo 2 7B Instruct)

**Finding: the approval of OLMo 2 7B Instruct was given before this was known, and it needs a new decision.**

- The OLMo 2 7B Instruct model card says the model "has been fine-tuned using a dataset mix with outputs generated from third party models and are subject to additional terms: Gemma Terms of Use" (https://ai.google.dev/gemma/terms). The weights are Apache-2.0 (metadata and body), but this extra term applies to the instruct model.
- The Gemma terms (last modified 2026-04-01, read in full) say that a model trained on Gemma-generated synthetic outputs is a "Model Derivative" (section 1.1(e)). Outputs themselves are not Model Derivatives. Distributing a derivative brings in conditions: passing the prohibited-use restrictions downstream, providing a copy of the agreement, and a Notice file for non-hosted distribution (section 3.1). No commercial-use restriction appears on the page.
- Consequence: a micro-model distilled from OLMo 2 7B Instruct's outputs would carry Gemma conditions, and the "Apache-2.0" label would not cover it. The Gemma 4 licence is separate and was not read.
- Not yet confirmed: whether the OLMo 2 weights' own LICENSE file exists and what it says about outputs; the licence of the training mixes (dolmino-mix-1124, tulu-3-sft-olmo-mixture) is not stated on the model card.

Status: OLMo 2 7B Instruct is **not usable as the teacher** until the founder decides. No data has been generated.

## Phase 5 teacher check: Qwen2.5-7B-Instruct (2026-12-01, read at source)

| Component | Role | Revision | Source | License | Use of outputs to train another model | Commercial use | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen2.5-7B-Instruct (`Qwen/Qwen2.5-7B-Instruct`) | teacher candidate, recommended | not pinned (pin the commit before generation) | https://huggingface.co/Qwen/Qwen2.5-7B-Instruct ; LICENSE at https://huggingface.co/Qwen/Qwen2.5-7B-Instruct/blob/main/LICENSE | Apache License 2.0 (LICENSE file, "Copyright 2024 Alibaba Cloud"; model card metadata `apache-2.0`) | No clause restricts it. Apache 2.0 has no output-use term, and the model card names no third-party-output terms. | Yes, under Apache 2.0 (Section 2 grant) | recommended, not approved |

Notes:
- The "Built with Qwen" notice discussed in HF discussion 18 is an informal Qwen answer about the 72B licence. It is not in the 7B model card or the 7B LICENSE file, so it does not apply to 7B. Recheck if the teacher changes.
- Apache 2.0 Section 4 applies to redistributing the model weights, not to the outputs. A micro-model trained on outputs and shipped should keep copyright and attribution notices in the app's third-party list.
- Not checked: Qwen's separate terms of use or privacy policy, if any apply to the hosted or API version (not used here). Only the local weights are proposed.
- Metadata inconsistency: the model card's description says 8B, its body says 7.61B parameters. Irrelevant to licence; noted.

**Pinned (2026-12-01, approved by the founder):** Qwen2.5-7B-Instruct at commit `a09a35458c702b33eeacc393d103063234e8bc28` (checked through the Hugging Face API). Code: `training/caso_training/data_gen/teacher.py`. Teacher name: `qwen2.5-7b-instruct`. Greedy decoding, bf16.

## Phase 5 quantized teacher for the GPU run (2026-12-01, approved by the founder for the benchmark)

| Component | Role | Revision | Source | License | Use of outputs | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen2.5-7B-Instruct-GGUF, Q4_K_M, 2 shards (`Qwen/Qwen2.5-7B-Instruct-GGUF`) | quantized teacher for the RTX 4060 (8 GB VRAM), same weights as the pinned teacher | commit `bb5d59e06d9551d752d08b292a50eb208b07ab1f` (API, 2026-12-01) | https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF ; LICENSE at its root | Apache License 2.0 (LICENSE file read; model card metadata `apache-2.0`) | no restriction in the licence, as for the base model | benchmark only, not approved for data yet |
| llama-cpp-python (`abetlen/llama-cpp-python`) | runs the GGUF on the PC, not a project dependency | version to record on the PC | https://github.com/abetlen/llama-cpp-python | MIT (to confirm at source) | yes | benchmark only |

The quantizer is the official Qwen GGUF conversion of the same weights. The Q8_0 files (3 shards, about 8 GB) are not used: they do not leave room for the context on 8 GB of VRAM.
