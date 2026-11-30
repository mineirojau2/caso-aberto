# Memory and latency budget (plan, not measured)

This is a **plan to test**, derived from the targets in CLAUDE.md section 2.4. It is not a measurement. Every number is replaced by the bench result when the spikes run, and the table is then marked with the commit and the device.

## Memory (peak PSS of the whole engine)

| Module | 8 GB target (plan) | 4 GB target (plan) |
| --- | --- | --- |
| Language model (Boca and Mente text) | 1.6 GB | 0.8 GB (economy model) |
| Speech recognition | 0.4 GB | 0.2 GB |
| Speech synthesis (Portuguese voice) | 0.4 GB | 0.2 GB |
| Voice activity, world and orchestrator | 0.1 GB | 0.05 GB |
| App, runtime overhead and headroom | 0.5 GB | 0.25 GB |
| **Total** | **3.0 GB** (limit from section 2.4) | **1.5 GB** (limit from section 2.4) |

## Latency (end of speech to first audio)

| Stage | 8 GB target (plan) | 4 GB target (plan) |
| --- | --- | --- |
| Final speech recognition after the VAD endpoint | 0.20 s | 0.30 s |
| Mind (rule decision) | 0.05 s | 0.05 s |
| Mouth, first phrase | 0.45 s | 0.80 s |
| Voice, first sample | 0.30 s | 0.35 s |
| **Total** | **1.00 s** (limit from section 2.4) | **1.50 s** (limit from section 2.4) |

## What this implies now

- The 4 GB memory limit of 1.5 GB leaves about 1.25 GB for models after 0.25 GB of runtime overhead and headroom. That is tight for a language model with a Portuguese voice, and the spikes must check it first. If it fails, the report proposes a 4 GB target that is higher, or a text-only mode on that tier.
- The stage times above are guesses to test, not data. They are the first thing the bench should confirm, using the `end_of_speech` and `first_audio` markers plus per-stage markers that the app should add.
