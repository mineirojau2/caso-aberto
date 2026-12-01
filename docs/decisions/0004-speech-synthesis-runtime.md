# ADR 0004: Speech synthesis runtime (Portuguese voice), proposed

**Status:** proposed. No runtime is chosen for release. Piper is the runtime for internal tests only, per the founder's decision of 2026-12-01 (`docs/third_party.md`).

**Context:** ADR 0002 requires choosing each runtime by measurement. The candidates for Portuguese speech are Piper (`OHF-Voice/piper1-gpl`, GPL-3.0-or-later, with espeak-ng GPL-3.0 for phonemes), Kokoro-82M (Apache-2.0, but its pt-BR path uses espeak-ng, so it is blocked for a closed commercial app, see `docs/third_party.md`), and the own pt-BR voice (on hold). The licence position stops a release-grade choice until the founder decides (CLAUDE.md rule 4).

**Evidence so far (one spike run, one phone, not the bench protocol):**

| Measure | Result | Source |
| --- | --- | --- |
| Synthesis of one Portuguese sentence, voice `pt_BR-cadu-medium` | 875 ms for 3.18 s of audio; real-time factor about 0.28 | Founder's test of the Android TTS spike (PR #32 build) |
| Voice load | not recorded in this run | not measured |
| Time to first audio sample | not measured; the spike waits for the whole sentence before playing | the JNI bridge collects all chunks first |
| Memory (PSS) | not measured; the spike does not capture it | not measured |
| Host check of the same C API | 3.2 s of speech at 22050 Hz (HOST) | `libpiper` host build |

The sentence-level time is not the first-sample target. The budget's voice first-sample target is 0.30 s (8 GB) and 0.35 s (4 GB), so this run neither meets nor fails that target yet.

**Decision:** keep Piper as the internal test runtime. Do not choose it for release while espeak-ng (GPL-3.0) is in the pipeline. The next measurements are: time to the first chunk of `piper_synthesize_next` on the phone, the voice load time, and PSS during synthesis, all with the bench protocol and 3 repetitions.

**Consequences:**

- A release needs one of: the founder accepts GPL-3.0 for the whole app, a non-GPL Portuguese phonemiser, or a different voice path. Until then the choice stays open.
- The 875 ms figure is a single run. It is not a median and must not be quoted as a result without the repetitions.
- The device model is not recorded in the spike runs. It must be added to the bench file before any real report.
