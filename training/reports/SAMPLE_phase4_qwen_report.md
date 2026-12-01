# SAMPLE: Phase 4 text loop, backend `qwen`

Marker: SAMPLE (few cases, lexical metrics, host CPU timings, not a device measurement).
Backend: Qwen/Qwen2.5-0.5B-Instruct@7ae5576 (transformers fp32, CPU, greedy). Commit: 4d215be. Cases: 10 (requested 10, skipped by verifier: []). Turns: 40.

| Metric | Value |
| --- | --- |
| Act fidelity (lexical) | 1.00 |
| Persona ok (no meta term) | 1.00 |
| Contradiction, first raw line | 0.42 |
| Contradiction, final line | 0.00 |
| Length within max_words | 1.00 |
| Words per line (mean) | 6.6 |
| Fallback to template | 0.42 |
| Attempts per turn (mean) | 1.85 |
| Boca time, median / p90 (ms, host CPU) | 1873 / 2998 |
| Turn time, median / p90 (ms, host CPU) | 1874 / 2999 |

Act fidelity by act: deny 1.00, reveal 1.00

LLM judge: not run. Hand review: pending (see SAMPLE_phase4_hand_review_pending.csv).

Environment: {"python": "3.11.18", "platform": "Linux-6.18.44-fc-v1045-x86_64-with-glibc2.39", "torch": "2.15.0+cpu", "transformers": "4.57.1"}
