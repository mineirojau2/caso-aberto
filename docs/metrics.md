# Metrics

Exact definitions of the metrics in CLAUDE.md section 2.4. The bench (`bench/caso_bench`) computes the first four; the others need the spikes and the evaluation sets, which do not exist yet.

| Metric | Definition | Source | Status |
| --- | --- | --- | --- |
| Perceived latency | per turn: `first_audio` timestamp minus `end_of_speech` timestamp of the same turn, in ms. Reported as median and p90 over the turns of a repetition. | logcat markers | bench implemented, not measured |
| Latency drift | median latency of the first third of turns minus the last third (degradation under heat). | logcat markers | bench implemented |
| Peak memory | maximum `TOTAL PSS` (kB, shown as MB) of the app process over the session, from `dumpsys meminfo`. | `dumpsys meminfo` every sample interval (10 s by default) | bench implemented |
| Battery | `level` at the first sample minus `level` at the last sample, in integer percent, over a 30-minute session. At least 3 repetitions. | `dumpsys battery` | bench implemented; resolution 1 point |
| Temperature | maximum battery temperature in Celsius over the session. | `dumpsys battery` (tenths of a degree) | bench implemented |
| WER | word error rate of speech recognition on the game test set. | `training/stt_eval` (to build) | pending |
| Naturalness | mean listener score, 1 to 5. | listening test (`tools/listening_test`, to build) | pending |
| Factual contradictions per match | count of replies that contradict the truth table in a match. | game logs (to define in Phase 4) | pending |
| Case verifier pass rate | share of generated cases that pass the verifier (target at least 95 percent over 10,000 cases). | `training/data_gen` (to build) | pending |

Every metric is reported with its raw CSV, the commit, the device and the model versions. The bench records the commit (`-dirty` when the working tree has changes), the device profile and the scenario hash. It does not record model versions yet; the app contract has no field for them, so they must be added to `meta.json` before the first real report.
