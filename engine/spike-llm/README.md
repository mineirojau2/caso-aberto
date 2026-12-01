# Spike: llama.cpp (LLM runtime)

Host-only spike for Phase 1. It loads a GGUF model and answers one Portuguese prompt with greedy decoding.

- `CMakeLists.txt` fetches llama.cpp at a pinned commit (see `docs/third_party.md`).
- `src/llm_spike.cpp` prints the reply and one `SPIKE_RESULT` line.
- `scripts/run_llm_spike.sh` is the functional test. It needs `LLM_MODEL_PATH`; without it, it skips (exit 77).

Run:

```
LLM_MODEL_PATH=/path/to/qwen2.5-0.5b-instruct-q4_k_m.gguf engine/spike-llm/scripts/run_llm_spike.sh
```

Timings from this script are **HOST** numbers. They are not phone measurements. Device runs (Android NDK build, 4 GB and 8 GB devices, bench protocol) are still pending.
