# Metrics

Exact definitions of the metrics in CLAUDE.md section 2.4. This file gets concrete formulas during Phase 1, when the bench exists.

- **Perceived latency:** time from the end of speech detected by VAD to the first audio of the reply.
- **Per-stage latency (orchestrator):** `stt_final_ms` (end of speech to final text), `mind_ms` (0 when the response was anticipated), `first_sentence_ms` (to the first checked sentence on screen), `tts_first_sample_ms` (to the first synthesized audio), `first_audio_ms` (to the first audio handed to the player; this is the perceived latency).
- **Anticipation hit rate:** hits / (hits + misses), over turns that had a speculation to check. `started` counts speculations begun.
- **Anticipation time saved:** for each hit, the generation time minus the time still spent waiting after the final text arrived (never negative). Summed over the session.
- **Barge-in:** a turn with `interrupted = true` and `completed = false`.
- **Memory:** peak PSS of the process during a 30-minute standard session.
- **Battery:** charge difference during a 30-minute standard session, at least 3 repetitions.
- **WER:** word error rate of speech recognition on the game test set.
- **Naturalness:** mean listener score, 1 to 5.
- **Factual contradictions per match:** count of replies rejected or delivered in contradiction with the truth table.
- **Case verifier pass rate:** share of generated cases that pass the verifier (target at least 95 percent over 10,000 cases).

Every metric is reported with its raw CSV, the commit, the device and the model versions.
