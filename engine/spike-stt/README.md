# Spike: whisper.cpp (speech recognition)

Host-only spike for Phase 1. It runs `whisper-cli` on a pt-BR clip and scores the transcript with word error rate (WER).

- `CMakeLists.txt` fetches whisper.cpp at a pinned commit (see `docs/third_party.md`).
- `scripts/run_stt_spike.sh` is the functional test. It needs `WHISPER_MODEL_PATH` (multilingual `ggml-base.bin`). Without it, it skips (exit 77). The WER threshold is a smoke check for the spike (`MAX_WER`, default 0.25). It is not the target in `docs/metrics.md`.
- `fixtures/ref_pt_01.wav` and `ref_pt_01.txt`: a 4.2 s pt-BR clip and its reference text. The clip was generated internally with Piper (GPL-3.0, internal use only) and the `pt_BR-cadu-medium` voice.

Run:

```
WHISPER_MODEL_PATH=/path/to/ggml-base.bin engine/spike-stt/scripts/run_stt_spike.sh
```

The timings are **HOST** numbers. They are not phone measurements. The clip is one sentence and does not measure the WER target in the plan. The game test set (about 300 questions, several accents) is part of Phase 2.
