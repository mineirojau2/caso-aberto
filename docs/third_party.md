# Third-party components

Every model, library, voice and dataset must be listed here with source, version, license and commercial-use permission (CLAUDE.md rule 4). If a license is unclear, stop and ask the founder first.

| Component | Role | Version | Source | License | Commercial use | Status |
| --- | --- | --- | --- | --- | --- | --- |
| jsonschema | schema validation (training) | 4.26.0 | PyPI | MIT | yes | in use |
| pytest | tests (training) | 9.1.1 | PyPI | MIT | yes | in use |
| ruff | lint (training) | 0.8.6 | PyPI | MIT | yes | in use |
| mypy | type check (training) | 1.13.0 | PyPI | MIT | yes | in use |
| androidx.core | FileProvider for sharing the bench file (sample app) | 1.13.1 | Google Maven | Apache-2.0 (to confirm at source) | yes (to confirm) | in use |
| junit | unit tests (engine, sample; not shipped) | 4.13.2 | Maven Central | EPL-1.0 (to confirm at source) | yes, tests only | in use |
| Silero VAD (model `silero_vad.onnx`, sha256 f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31) | voice activity detection (spike-vad, Phase 1) | v5 | https://github.com/snakers4/silero-vad (file `src/silero_vad/data/silero_vad.onnx`) | MIT, Copyright (c) 2020-present Silero Team (license text bundled as `engine/spike-vad/src/main/assets/silero_vad.LICENSE.txt`) | yes | in spike, not shipped |
| com.microsoft.onnxruntime:onnxruntime-android | ONNX inference for the VAD spike | 1.19.2 | Maven Central (source of record; the GitHub repo may be unavailable) | MIT (declared in the POM `licenses` block, https://opensource.org/licenses/MIT) | yes | in spike, not shipped |

Candidates for Phase 1 (LLM runtime, STT, TTS) are not listed yet because nothing has been tested. No STT is registered: none may be used until its license is recorded here.
