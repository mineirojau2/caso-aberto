# Speech recognition evaluation (Phase 2)

WER on the recorded test set, comparing at least two models, one of them the generic model of the same size (CLAUDE.md section 2.4). Code: `training/caso_training/stt/` (`wer.py`, `evaluate.py`). Tests: `training/tests/test_stt_*.py`.

**Status: the evaluator is built and tested with a fake engine. No WER number exists yet, because there are no recordings.** Do not quote any number until a real run exists on real recordings.

## Run

From `training/`, once `tools/recorder/data/` has recordings:

```
uv run python -m caso_training.stt.evaluate \
    --root ../tools/recorder/data \
    --model "whisper-base-generic=whisper-cli -m /path/ggml-base.bin -l pt -nt -f {wav}" \
    --model "candidate=/path/to/other-engine {wav}" \
    --baseline whisper-base-generic \
    --out results
```

- Each `--model` is a command that takes a WAV path and prints the transcript. The engine must be licensed and recorded in `docs/third_party.md` first. The whisper.cpp example command is not run here.
- Output in `--out`: per-utterance CSV, a Markdown report and a JSON summary. Files are named `SAMPLE_` unless `dataset.json` says `"status": "real"`.
- Metrics: WER with a 95% bootstrap interval, and a paired difference to the baseline with its interval. Times are labelled HOST (not device measurements).
- Metric definition and normalisation: `training/caso_training/stt/wer.py` (version 2). Numbers and times are spelled out in pt-BR on both sides before scoring (`numbers_pt.py`), decided by the founder on 2026-12-01.
