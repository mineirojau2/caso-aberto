# ADR 0005: Speech recognition runtime (Portuguese), proposed

**Status:** proposed. **No runtime is chosen.** The measured candidate misses the latency target by a wide margin.

**Context:** ADR 0002 requires choosing each runtime by measurement. The budget (`docs/budget.md`) asks for final speech recognition in 0.20 s (8 GB) and 0.30 s (4 GB) after the VAD endpoint. The candidates are whisper.cpp (MIT, pinned), sherpa-onnx (Apache-2.0, streaming, pt-BR to test), and others listed in CLAUDE.md section 4.2.

**Evidence so far (one spike run, one phone, not the bench protocol):**

| Measure | Result | Source |
| --- | --- | --- |
| Model | whisper `ggml-base` (MIT), whisper.cpp at a pinned commit, 4 threads, CPU, release native build | `engine/spike-stt-android` |
| Clip | `engine/spike-stt/fixtures/ref_pt_01.wav`, 4.2 s, 16 kHz mono | `docs/third_party.md` |
| Transcription with beam search (size 5) | 8153 ms (PR #31 run); 8138 ms (founder's latest test) | device runs |
| Real-time factor | about 1.9 (8.1 s of compute for 4.2 s of audio) | computed |
| Model load | 613 ms | PR #31 run |
| Accuracy | the transcript matched the reference on this one clip (WER 0.000), which is one clip only | device run |
| Greedy decoding (earlier run) | 8061 ms | earlier build |

Beam search is not the cause of the time: greedy took about the same. The earlier 343 s run was a debug native build, fixed by building Release (PR #30).

**Decision:** no runtime is chosen. whisper-base with this setup does not meet the budget's final-recognition target (0.20 s or 0.30 s after the endpoint). The clip is also one utterance, so it says nothing about streaming or noise. Next measurements, in this order:

1. sherpa-onnx streaming, pt-BR model, licence checked at source and recorded in `docs/third_party.md` first.
2. A smaller whisper model, with the accuracy loss measured on a set of clips, not one.
3. The measurement on the bench protocol with 3 repetitions and the device model recorded.

**Consequences:**

- If no candidate meets the target, the report says so and proposes a higher target for the 4 GB tier, as CLAUDE.md section 8 asks.
- The WER 0.000 on one clip is not evidence of accuracy in use.
