# Spike measurements, STT decoding and model settings (2026-12-01, session 2)

**Status:** one phone, one clip, three runs per setting. Not a result under ADR 0002. It only says which whisper setting to use next, and what is still far from the target.

**Device:** the founder's phone. The screenshot does not show the model or Android version. Confirm before any comparison with session 1 (Xiaomi 220333QL).

**Source:** the on-screen report of "Medir 5 configurações (3x cada)" in the STT spike APK from the `main` merge of PR #38. The screenshot was checked against the numbers relayed by the coordinator. The fifth setting (q5_1, greedy, 4 threads) is cut off in the screenshot and is **not recorded here**.

**Clip:** `ref_pt_01.wav`, 4.2 s of Portuguese speech. Reference text (setting 1): "Eu estava na cozinha lavando a louça quando ouvi o barulho no quarto três."

## Results

| Setting | Median transcription | Three runs | Transcript vs reference |
| --- | --- | --- | --- |
| f16 base, beam 5, 4 threads (current) | 8345 ms | 8414, 8154, 8345 | reference |
| f16 base, greedy, 4 threads | 6679 ms | 7137, 6630, 6679 | different: "Lavanda Loça", "ouviu" |
| f16 base, greedy, 2 threads | 12548 ms | 12618, 12548, 12545 | different (same words as greedy 4 threads) |
| q5_1 base, beam 5, 4 threads | 6268 ms | 6106, 6289, 6268 | **same as reference** |
| q5_1 base, greedy, 4 threads | not recorded | | |

## What this session shows

- **Quantized beam 5 is the best setting tested.** It matches the reference transcript and is about 25 % faster than the current f16 beam 5 (6268 ms against 8345 ms, median of three). It is also 60 MB instead of 148 MB.
- **Greedy decoding loses words.** It is faster than beam 5 on f16, but the transcript changes ("Lavanda Loça", "ouviu"). The beam search exists for this reason.
- **Two threads is much slower than four** (12.5 s against 6.7 s, greedy f16). Four threads is the better setting here.
- **Still far from the target.** The transcription alone takes about 6.3 s for 4.2 s of speech. The target in the project spec is under 1.0 s of perceived latency for the whole turn, and this step alone is far above it. Tuning this decoder does not reach that target.

## Not shown

- Only one clip and one phone. No word error rate on a test set of questions (that set does not exist yet, see the spec, Phase 2).
- No memory or battery numbers for this step.
- No live speech.

## Next step proposed

1. Measure whisper tiny (q5_1 if available) on the same clip, with the transcript compared to the reference. It is smaller and faster, but may lose words.
2. Time how long the CPU stays busy per second of speech, to see if four threads are saturating the phone.
3. Look again at streaming recognition once a Portuguese streaming model is found (none is in the sherpa-onnx index yet, see the earlier note).
