# Listening test kit (Phase 7)

Internal kit for measuring voice naturalness (1 to 5) and whether volunteers can tell when a character is lying. CLAUDE.md section 8, Phase 7.

**Status:** kit is built and tested with a stand-in backend. It has **not** been run with a real voice model, and there are **no listening scores**. Results appear only after real volunteers rate real audio.

**Do not ship this kit or its audio.** Piper is GPL-3.0-or-later (and its phonemiser espeak-ng is GPL-3.0). The founder keeps it as an internal test runtime only (`docs/decisions/0004-speech-synthesis-runtime.md`, `docs/third_party.md`).

## Files

- `kit.py`: CLI with four steps: `plan`, `synthesize`, `form`, `analyze`.
- `piper_backend.py`: optional Piper adapter (imported only with `--backend piper`; internal test runtime, not a repo dependency).
- `form_template.html`: offline volunteer form in Brazilian Portuguese. No network calls; it exports a CSV.
- `cases.example.json`: example cases (placeholder text, not a tested case set).
- Logic and tests are in `training/caso_training/listening.py`, `prosody.py` and `training/tests/`.

## Steps

Run from `training/` (after `make setup`):

```
uv run python ../tools/listening_test/kit.py plan --cases ../tools/listening_test/cases.example.json
uv run python ../tools/listening_test/kit.py synthesize --voice-dir /path/to/piper/voices   # needs piper-tts installed, see below
uv run python ../tools/listening_test/kit.py form
uv run python ../tools/listening_test/kit.py analyze --responses respostas_teste_audicao.csv
```

Output goes to `tools/listening_test/build/` (git-ignored):

- `build/internal/`: `plan.json`, `key.json` (sample → condition), `manifest.json`. **Never send to volunteers.**
- `build/volunteer/`: `index.html` and `audio/SAMPLE_<id>.wav`. This is the only folder volunteers see.

## Design

- Each case gives two samples: `prosody` (full mapping from `PolicyAction`, including tells) and `flat` (neutral prosody, same text). Comparing them shows whether the prosody changes the rating.
- Sample ids are hashes of seed, case and variant. Order follows the ids, not the cases. The form shows no text, condition or lie flag.
- Ratings: naturalness 1 to 5, and "does the character seem to be lying?" (sim / não / não sei). `analyze` reports the mean naturalness and the "sim" rate for lying and truthful samples, per variant.
- Samples are named `SAMPLE_*` so they can't be confused with real results (CLAUDE.md rule 1).

## Voices

`synthesize` looks for `<voice_id>.onnx` in `--voice-dir`. The voice ids are in `training/configs/voice_phase7.json`: `pt-br-m1`, `pt-br-f1`, `pt-br-f2`. Until more voices exist, link each id to the voice that is available, for example `ln -s pt_BR-cadu-medium.onnx pt-br-f1.onnx`. Characters that share a voice are then told apart only by prosody and tells.

## Known limits

- Piper has no pitch control. `pitch_shift` is in the spec but not rendered; the manifest records `pitch_shift_rendered: false`.
- `piper_backend.py` was written against the piper1-gpl Python API (`PiperVoice.load`, `synthesize`, `SynthesisConfig(length_scale=…)`). It has not been run with a real model.
- No voice model is in the repository. The pipeline spike's Piper voice has to be provided.
