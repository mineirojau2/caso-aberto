# Metrics

Exact definitions of the metrics in CLAUDE.md section 2.4. The bench (`bench/caso_bench`) computes the first four; the others need the spikes and the evaluation sets, which do not exist yet.

| Metric | Definition | Source | Status |
| --- | --- | --- | --- |
| Perceived latency | per turn: `first_audio` timestamp minus `end_of_speech` timestamp of the same turn, in ms. Reported as median and p90 over the turns of a repetition. | logcat markers (adb path) or `BenchHooks` events in the app file (no-USB path) | bench implemented; needs the engine hooks; not measured |
| Latency drift | median latency of the first third of turns minus the last third (degradation under heat). | logcat markers | bench implemented |
| Peak memory | maximum `TOTAL PSS` (kB, shown as MB) of the app process over the session. | `dumpsys meminfo` (adb path) or `Debug.MemoryInfo.totalPss` read by the app (no-USB path), every 10 s | bench implemented; not measured |
| Battery | `level` at the first sample minus `level` at the last sample, in integer percent, over a 30-minute session. At least one valid session for now (more repetitions at the end of the project). | `dumpsys battery` (adb path) or `BatteryManager` in the app (no-USB path) | bench implemented; resolution 1 point |
| Temperature | maximum battery temperature in Celsius over the session. | `dumpsys battery` or `BatteryManager` (tenths of a degree) | bench implemented; not measured |
| WER | word error rate of speech recognition on the game test set. Corpus WER = total word edits / total reference words; accents kept; numbers and times spelled out in pt-BR on both sides (normalisation version 2); 95% bootstrap interval (`training/caso_training/stt/wer.py`). | `training/caso_training/stt/evaluate.py` | pending: no recordings yet |
| Naturalness | mean listener score, 1 to 5. | listening test (`tools/listening_test`, to build) | pending |
| Factual contradictions per match | count of replies that contradict the truth table in a match. | `training/caso_training/dialogue` (Phase 4 text loop) | SAMPLE: first raw line 0.42, final line 0.00 (10 cases, Qwen Boca v0, see `training/reports/SAMPLE_phase4_qwen_report.md`); per-match definition in game logs still pending |
| Act fidelity (Phase 4, lexical) | reply states the same rooms and times as the act content (reveal, deny), or none (deflect, omit). Lexical proxy: it does not read negation or meaning. | `dialogue/metrics.py` | SAMPLE only; must be checked by the LLM judge and the hand sample |
| Persona consistency (Phase 4, lexical) | share of replies with no meta term ("assistente", "inteligência artificial", "modelo de linguagem", "como uma IA"). | `dialogue/metrics.py` | SAMPLE only |
| Length (Phase 4) | share of replies within the act max_words, and words per line. | `dialogue/metrics.py` | SAMPLE only |
| Boca latency (Phase 4) | wall-clock ms of the model call, median and p90 over turns, on host CPU. Not a device measurement. | `dialogue/boca.py` | SAMPLE only; device measurement pending |
| LLM judge agreement (Phase 4) | agreement of the development-only judge with the founder hand sample (fidelity and persona, 1 to 5). | `training/reports/SAMPLE_phase4_hand_review_pending.csv` | pending: judge not run; hand review not done |
| Case verifier pass rate | share of generated cases that pass the verifier (target at least 95 percent over 10,000 cases). | `training/data_gen` (to build) | pending |

Every metric is reported with its raw CSV, the commit, the device and the model versions. The bench records the commit (`-dirty` when the working tree has changes), the device profile and the scenario hash. It does not record model versions yet; the app contract has no field for them, so they must be added to `meta.json` before the first real report.

## Two sources, one mark

- **adb path** (`python -m caso_bench run`): measured from outside the phone. Valid as a measurement.
- **no-USB path** (`python -m caso_bench import`, file from the app's bench mode): the app measures itself. Results carry the mark `SELF_REPORTED` in folder names and summaries (ADR 0003). The mark is not in CLAUDE.md rule 1 yet, so the founder must confirm it.

The two paths are not mixed in one series. The import command refuses files from different builds or devices in one run.

## Orchestrator (Phase 8)

- **Per-stage latency:** `stt_final_ms` (end of speech to final text), `mind_ms` (0 when the response was anticipated), `first_sentence_ms` (to the first checked sentence on screen), `tts_first_sample_ms` (to the first synthesized audio), `first_audio_ms` (to the first audio handed to the player; this is the perceived latency). Measured only on a phone; emulator rows are marked EMULATOR and are not results.
- **Anticipation hit rate:** hits / (hits + misses), over turns that had a speculation to check. `started` counts speculations begun.
- **Anticipation time saved:** for each hit, generation time minus the time still spent waiting after the final text arrived, never negative. Summed over a session.
- **Barge-in:** a turn with `interrupted = true` and `completed = false`.
