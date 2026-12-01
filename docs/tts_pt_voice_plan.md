# Plan: our own Portuguese (pt-BR) TTS voice

Status: **proposal, not approved.** No training or spend until the founder approves this plan (CLAUDE.md, rule 10).
Date: 2026-12-01. Owner: Claude Code, for the founder's review.

## Why

Every pre-trained pt-BR voice we checked is blocked for a closed commercial app:

- Piper (current `piper1-gpl`) and espeak-ng are GPL-3.0 (see `docs/third_party.md`).
- Kokoro's pt-BR path uses espeak-ng (GPL-3.0).
- MMS-TTS Portuguese (CC-BY-NC-4.0) and XTTS-v2 (CPML) are non-commercial.
- The only Piper pt-BR voices that are CC0 (`cadu`, `jeff`) still run on the GPL runtime.

So the voice must be trained on licences we can use, with a model and a text front end that carry no GPL dependency.

## 1. Training data (licence must be permissive for commercial use)

| Source | Licence | Notes | Status |
| --- | --- | --- | --- |
| Our own recordings (founder and volunteers, with written consent, CLAUDE.md Phase 2) | ours, with a signed release from each speaker | Best control of quality and of the licence. Needs a recording setup and consent forms | to plan |
| Common Voice, Portuguese (Mozilla) | CC0 for the audio and text, per Mozilla's terms | Many speakers, but noisy and uneven. Check the current terms and the Portuguese hours before use | to verify |
| OHF-Voice `voice-datasets` (used by Piper's CC0 pt-BR voices) | CC0, per the voice cards | Check the pt-BR datasets and hours at source | to verify |
| MLS Portuguese (OpenSLR) | CC BY 4.0 | Attribution needed. Audiobook speech, long segments, not a clean TTS set | to verify |

Rule: a dataset enters training only if its licence is recorded in `docs/third_party.md` and its dataset card is in `docs/dataset_cards/`. Non-commercial sources (for example CC BY-NC) are excluded.

## 2. Model (no GPL code, no pre-trained GPL weights)

- Candidate architectures with permissive licences to check at source: VITS (MIT) and Matcha-TTS (MIT). Both are to be confirmed in their LICENSE files before use.
- Start from scratch or from a permissively licensed base checkpoint only. Any base checkpoint needs its own licence recorded. Piper's checkpoints are excluded, because they come from GPL training code.

## 3. Text front end (no GPL phonemiser)

- Option A (preferred to test first): **grapheme (character) input.** Portuguese spelling is fairly regular, so a character-input model can avoid a phonemiser entirely. Test whether quality is acceptable.
- Option B: a permissive phonemiser, such as gruut (MIT), if its Portuguese language pack is confirmed and its own data licence is recorded. Not yet verified.
- Not allowed: espeak-ng, or any GPL component.

## 4. Where training runs and what it costs

- Training runs on a GPU, either the founder's machine or a rented cloud GPU. The choice and the price are decided after the plan is approved. **No cost estimate is given here, because none has been measured.** The first step is a short run on a small dataset to measure time per epoch and hardware use, then the full estimate.
- Any paid service needs the founder's approval (CLAUDE.md, rule 10).

## 5. Export and on-device

- Export to the runtime chosen for the app (ONNX Runtime is already in use for VAD, MIT). Check the exporter's licence before use.
- Measure real-time factor and memory on the three reference devices (CLAUDE.md section 9).

## 6. Acceptance criteria (pass or fail, decided before training)

- **Data:** only permissively licensed audio, with every dataset recorded in `docs/third_party.md`.
- **Licence check:** no GPL or non-commercial component in the training code, the front end, the base checkpoint or the runtime. Checked and recorded.
- **Quality:** mean opinion score of at least 3.5 out of 5 from listeners (CLAUDE.md, goal "naturalidade"), on a fixed set of sentences, with at least 20 listeners.
- **Intelligibility:** a Portuguese ASR model transcribes the synthesized sentences with a word error rate recorded and compared with the reference text. The threshold is set in the test plan before any run.
- **On device:** real-time factor below 1.0 on the intermediate reference device, and memory recorded on all three devices.
- **Reproducibility:** seeds, data version, config and checkpoint hash recorded for every run.

If the criteria are not met, the result is reported as it is, with the numbers. It is not adjusted after the fact.

## 7. Decisions the founder must make

1. Approve this plan, or change the criteria.
2. Choose the data source for the first run: own recordings, Common Voice, or both.
3. Approve the front end to test first (Option A or B).
4. Approve a budget for GPU time after the short measurement run.

## 8. Next steps after approval

1. Confirm the licences of the candidate datasets and models at source, and record them in `docs/third_party.md`.
2. Build the data pipeline and the dataset cards.
3. Run a short training measurement and report the time and hardware used.
4. Report the estimate and wait for approval before the full run.
