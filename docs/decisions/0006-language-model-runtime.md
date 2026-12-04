# ADR 0006: Language model runtime (Portuguese), accepted

**Status:** accepted by Wagner on 2026-12-04 (project thread). The game runtime is llama.cpp, with GGUF models. The comparison with the other candidates and the device measurements below are still open.

**Context:** ADR 0002 requires choosing each runtime by measurement. The candidates are llama.cpp (MIT, pinned), LiteRT/MediaPipe, ONNX Runtime GenAI and MLC LLM (CLAUDE.md section 4.2). The budget gives the language model 1.6 GB on the 8 GB tier and 0.8 GB (economy model) on the 4 GB tier.

**Evidence so far (spike, one phone, one run each, not the bench protocol):**

| Measure | Result | Source |
| --- | --- | --- |
| Runtime and model | llama.cpp at a pinned commit, Qwen2.5-0.5B-Instruct Q4_K_M (Apache-2.0 model), release native build | `engine/spike-llm-android` |
| Model load | 1400 ms | PR #31 run |
| Generation of one answer (at most 40 tokens, stops at the first sentence) | 874 ms (PR #31 run); 853 ms (founder's latest test) | device runs |
| Answer | correct for the one question asked, per the founder's test | device run |
| Memory (PSS) | not measured; the spike does not capture it | not measured |

The model file is 491 MB on disk, and its PSS while loaded is not yet known, so the memory budget cannot be checked from this run.

**Decision:** llama.cpp (GGUF) is the language model runtime of the game. Wagner accepted this on 2026-12-04.

**Why:** it is the candidate with a working Portuguese spike on the phone (load 1,4 s, one answer in about 0,9 s, on one run), it already runs in the Kotlin engine (`engine/dialogue-core` and the llama bridge of the game), and GGUF models are the format used for export (see Decisões in `docs/PROGRESSO.md`). MIT licence, pinned commit.

**What the choice does not settle:** the measurements below still have to be done before the budget is checked. Measure PSS during generation on the reference device, load and generation time over 3 repetitions with the bench protocol, and compare at least one other candidate on the same prompts. If the measurements break the budget in `docs/budget.md`, this ADR is reopened.

**Consequences:**

- The model's own licence file in the source repository must be checked before release (open item in `docs/third_party.md`).
- A single question is not a quality measure. The text quality needs a set of prompts, scored with a written rule.
