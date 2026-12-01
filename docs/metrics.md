# Metrics

Exact definitions of the metrics in CLAUDE.md section 2.4. The bench (`bench/caso_bench`) computes the first four; the others need the spikes and the evaluation sets, which do not exist yet.

| Metric | Definition | Source | Status |
| --- | --- | --- | --- |
| Perceived latency | per turn: `first_audio` timestamp minus `end_of_speech` timestamp of the same turn, in ms. Reported as median and p90 over the turns of a repetition. | logcat markers (adb path) or `BenchHooks` events in the app file (no-USB path) | bench implemented; needs the engine hooks; not measured |
| Latency drift | median latency of the first third of turns minus the last third (degradation under heat). | logcat markers | bench implemented |
| Peak memory | maximum `TOTAL PSS` (kB, shown as MB) of the app process over the session. | `dumpsys meminfo` (adb path) or `Debug.MemoryInfo.totalPss` read by the app (no-USB path), every 10 s | bench implemented; not measured |
| Battery | `level` at the first sample minus `level` at the last sample, in integer percent, over a 30-minute session. At least one valid session for now (more repetitions at the end of the project). | `dumpsys battery` (adb path) or `BatteryManager` in the app (no-USB path) | bench implemented; resolution 1 point |
| Temperature | maximum battery temperature in Celsius over the session. | `dumpsys battery` or `BatteryManager` (tenths of a degree) | bench implemented; not measured |
| WER | word error rate of speech recognition on the game test set. | `training/stt_eval` (to build) | pending |
| Naturalness | mean listener score, 1 to 5. | listening test (`tools/listening_test`, to build) | pending |
| Factual contradictions per match | count of replies that contradict the truth table in a match. | game logs (to define in Phase 4) | pending |
| Case verifier pass rate | share of generated cases that pass the verifier (target at least 95 percent over 10,000 cases). | `training/data_gen` (to build) | pending |

Every metric is reported with its raw CSV, the commit, the device and the model versions. The bench records the commit (`-dirty` when the working tree has changes), the device profile and the scenario hash. It does not record model versions yet; the app contract has no field for them, so they must be added to `meta.json` before the first real report.

## Two sources, one mark

- **adb path** (`python -m caso_bench run`): measured from outside the phone. Valid as a measurement.
- **no-USB path** (`python -m caso_bench import`, file from the app's bench mode): the app measures itself. Results carry the mark `SELF_REPORTED` in folder names and summaries (ADR 0003). The mark is not in CLAUDE.md rule 1 yet, so the founder must confirm it.

The two paths are not mixed in one series. The import command refuses files from different builds or devices in one run.
