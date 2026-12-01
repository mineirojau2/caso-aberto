# SAMPLE: Phase 4 text loop, backend `control`

Marker: SAMPLE (few cases, lexical metrics, host CPU timings, not a device measurement).
Backend: control: template only, no model. Commit: 4d215be. Cases: 10 (requested 10, skipped by verifier: []). Turns: 40.

| Metric | Value |
| --- | --- |
| Act fidelity (lexical) | 1.00 |
| Persona ok (no meta term) | 1.00 |
| Contradiction, first raw line | 0.00 |
| Contradiction, final line | 0.00 |
| Length within max_words | 1.00 |
| Words per line (mean) | 6.5 |
| Fallback to template | 1.00 |
| Attempts per turn (mean) | 0.00 |
| Boca time, median / p90 (ms, host CPU) | nan / nan |
| Turn time, median / p90 (ms, host CPU) | 0 / 0 |

Act fidelity by act: deny 1.00, reveal 1.00

LLM judge: not run. Hand review: pending (see SAMPLE_phase4_hand_review_pending.csv).

Environment: {"python": "3.13.18", "platform": "Linux-6.18.44-fc-v1045-x86_64-with-glibc2.39", "torch": "not installed", "transformers": "not installed"}
