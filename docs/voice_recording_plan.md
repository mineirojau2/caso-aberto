# Voice recording and a licensed voice (Phase 7)

Status: **prepared, nothing recorded, no voice chosen.** Code and documentation only. Nothing was run on the founder's PC, which is busy generating the 1,000-pair batch.

## 1. Licence position for a voice

No pre-trained pt-BR voice reviewed so far is clear for a closed commercial app. The reasons are recorded in `docs/third_party.md` on the unmerged branches (`docs/piper-internal-use`, `claude/pt-voice-candidates`):

| Voice or runtime | Problem | Status |
| --- | --- | --- |
| Piper runtime and espeak-ng | GPL-3.0 | Founder decision 2026-12-01: internal use and tests only, no release, no commercial use |
| Kokoro-82M pt-BR path | Apache-2.0 model, but its pt-BR phonemiser is espeak-ng (GPL-3.0) | Blocked for commercial use |
| Piper `cadu`, `jeff` (CC0), `faber` (CC BY 4.0, Hi-Fi TTS attribution) | Voice licence is fine, but they run on the GPL runtime | Blocked with the runtime |
| Piper `edresson` | Base voice is CC BY-NC-SA 4.0 | Blocked, non-commercial |
| MMS-TTS Portuguese, XTTS-v2 | Non-commercial licences (per the own-voice plan) | Not usable |

The own-voice plan (`docs/tts_pt_voice_plan.md`, branch `docs/tts-pt-own-voice-plan`) is on hold.

**Search done on 2026-12-02** (standard web search, results not verified at source). It surfaced some pt-BR TTS models and datasets, such as the TTS-Portuguese corpus (arXiv 2005.05144), Common Voice through Mozilla Data Collective, and a few community checkpoints. Their licences are **not confirmed**. None may be used until its licence is read at the source and recorded in `docs/third_party.md`.

### The route that can be commercial now

Recordings made by the people who sign a release: the founder and volunteers, with written consent and a release that covers commercial use. This is the path Phase 7 already names. It needs no third-party licence. The cost is time: a voice from recordings needs a training run, which is a later decision.

## 2. Decision for the founder

1. Record our own voice data for the commercial route (recommended). Options:
   - (a) founder plus volunteers, with signed releases;
   - (b) hire a voice actor with a commercial-use contract;
   - (c) keep Piper for internal tests and postpone the commercial voice.
2. Approve the consent text in section 4 (draft, for review before anyone signs).

## 3. Recording kit (already on main)

The Phase 2 recorder is on `main`: `tools/recorder/recorder.py` with the 300-question script `tools/recorder/prompts/perguntas_pt_br_v1.json`. Consent is versioned, each volunteer is identified by a code, and files are checked for format, length, silence and clipping. Takes are git-ignored. No recordings exist yet.

Format for takes: 16 kHz, 16-bit, mono WAV, named `Q001.wav` to `Q300.wav`.

## 4. Consent (draft, needs review) (draft, needs review)

Each speaker signs before the first take, and gets a copy. The form must state:

- who records, what is recorded (their voice reading given phrases), and why;
- that the recordings may be used to build voices for a commercial game, and that the voices may be sold or licensed;
- that the speaker is not replaced in the game by a person who did not agree, and whether a voice can be imitated later;
- where the files are kept (the founder's machine, not uploaded), who can access them, and for how long;
- that consent can be withdrawn, and what happens to the takes and any trained voice after withdrawal;
- the speaker's name, date, and a consent id stored in `manifest.csv` notes.

Consent wording is a legal question. Have it reviewed before the first signature.

## 5. Listening-test kit (already on main)

The Phase 7 kit is on `main`: `tools/listening_test/kit.py` (plan, synthesize, form, analyze). It is internal only, because the Piper runtime is GPL-3.0 (see `docs/third_party.md`). It has not been run with a real voice, and there are no scores.

Acceptance rules for the voice (from CLAUDE.md section 2.4 and the own-voice plan):

- naturalness mean at least 3.5 (goal), at least 3.0 (minimum);
- at least 20 listeners for a result to count;
- the test is reported as it is, with the numbers. It is not changed after the run.

## 6. Done for this phase (status)

- [x] recorder and 300-question script (on main, Phase 2)
- [x] listening-test kit (on main, Phase 7)
- [ ] consent text reviewed
- [ ] voice choice approved
- [ ] recordings made (founder or voice actor)
- [ ] listening test run with 20 or more listeners

## 7. Not done, on purpose

- Nothing recorded, nothing installed, no model downloaded, no TTS run.
- No voice is added to `docs/third_party.md`, because none is chosen yet.
