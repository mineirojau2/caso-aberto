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

Candidates for Phase 1 (LLM runtime, STT, VAD, TTS) are not listed yet because nothing has been tested.
