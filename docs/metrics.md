# Metrics

Exact definitions of the metrics in CLAUDE.md section 2.4. This file gets concrete formulas during Phase 1, when the bench exists.

- **Perceived latency:** time from the end of speech detected by VAD to the first audio of the reply.
- **Memory:** peak PSS of the process during a 30-minute standard session.
- **Battery:** charge difference during a 30-minute standard session, at least 3 repetitions.
- **WER:** word error rate of speech recognition on the game test set.
- **Naturalness:** mean listener score, 1 to 5.
- **Factual contradictions per match:** count of replies rejected or delivered in contradiction with the truth table.
- **Case verifier pass rate:** share of generated cases that pass the verifier (target at least 95 percent over 10,000 cases).

Every metric is reported with its raw CSV, the commit, the device and the model versions.
