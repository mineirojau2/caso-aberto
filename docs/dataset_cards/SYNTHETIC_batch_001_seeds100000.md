# Dataset card: batch_001_seeds100000 (Phase 5, GPU teacher)

Marker: `SYNTHETIC`. Teacher-generated pairs from one batch. This card reports the batch and its limits, not a model result (CLAUDE.md rule 1).
Card version: 0.1. Figures below were reported by the founder from the run; the file itself was not re-read for this card, so the counts must be checked with the batch file before any merge (see "Not verified").

## Origin

- File: `batch_001_seeds100000_20261203-114654.jsonl` (with `.stats.json` beside it).
- Cases: case seeds from 100000 on, in order. Seeds that fail the verifier are skipped and recorded in the stats file.
- Teacher: Qwen/Qwen2.5-7B-Instruct-GGUF@bb5d59e06d9551d752d08b292a50eb208b07ab1f (Q6_K, 2 shards, llama.cpp with the GPU, all layers offloaded). Revision and licence: `docs/third_party.md`.
- Teacher approval: provado pelo fundador, em 03/12/2026, professor Q6_K. Batch accepted by the founder on 2026-12-03.
- Generator version (`pair_version`): 0.14.
- Run location: GPU PC, generator run from `wt-mc00zf-port`. Pipeline commit: not recorded.

## Size and filters

| Item | Value |
| --- | --- |
| Target pairs | 1000 |
| Accepted | 879 (87.9%) |
| Rejected | 121 (12.1%) |

Filters: the same as the Phase 5 generator (`check_reply`, fiscal decision on the act, length, no repeated sentence, secret leak check).

## Known limits (from the founder's review)

- 290 replies open with "Senhor," (the same opening word in many lines). This is repetitive style, not a fact error.
- 473 replies use a vocative that breaks the style rule of the persona. These lines are in the batch; they are not removed here.
- The fact check is lexical (rooms and times), not semantic (ADR 0009).

## Not verified in this card

- Exact line count of the `.jsonl`, the sha256, the next seed, the rejection reasons, and the test split. Compute them from the file with `merge_batches.py` and `sha256sum` before any training use.
- Whether the `.jsonl` is complete (the batch was accepted, so the founder reports it as final).
