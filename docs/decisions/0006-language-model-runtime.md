# ADR 0006: Language model runtime (Portuguese), proposed

**Status:** proposed. The runtime is a candidate in the spike, not chosen. No comparison with the other candidates has been run.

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

**Decision:** keep llama.cpp as the spike runtime. Do not choose it yet. Before any choice, measure PSS during generation on the reference device, the load and generation time over 3 repetitions with the bench protocol, and compare at least one other candidate on the same prompts.

**Consequences:**

- The model's own licence file in the source repository must be checked before release (open item in `docs/third_party.md`).
- A single question is not a quality measure. The text quality needs a set of prompts, scored with a written rule.
