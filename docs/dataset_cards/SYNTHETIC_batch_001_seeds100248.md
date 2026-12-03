# Dataset card: batch_001_seeds100248 (Phase 5, GPU teacher, second Q6_K batch)

Marker: `SYNTHETIC`. Teacher-generated pairs from one batch. This card reports the batch and its limits, not a model result (CLAUDE.md rule 1).
Card version: 0.1. The figures below were given by the coordinator from the batch stats file (`batch_001_seeds100248_20261203-180033.stats.json`). That file and the batch `.jsonl` were not read for this card. Counts that the reviewer must check against the file are listed under "Not verified".

## Origin

- File: `batch_001_seeds100248_20261203-180033.jsonl` (with `.stats.json` beside it).
- Cases: case seeds 100248 to 100500, in order (253 seeds). Seeds that fail the verifier are skipped and recorded in the stats file.
- Next seed after this batch: 100501.
- Teacher: Qwen/Qwen2.5-7B-Instruct-GGUF@bb5d59e (Q6_K GGUF, llama.cpp, gpu_layers=-1, sampled t=0.8, top_p=0.9). Revision and licence: `docs/third_party.md`.
- Generator version (`pair_version`): 0.14.
- Run location: GPU PC. Pipeline commit: not recorded.
- Seed overlap: no `pair_id` or seed overlap with batch 01 (seeds 100000 to 100247), checked by the coordinator, not by a file-level check in this card.
- Not used: the partial file `lote_02` (seeds 100248 to 100470, 223 cases). It was discarded for this batch and is not part of this card.

## Size and filters

| Item | Value |
| --- | --- |
| Target pairs | 1000 |
| Pairs in the batch | 1000 |
| Accepted | 879 (87.9%) |
| Failed on all attempts (accepted False) | 121 (12.1%) |
| Discarded attempts (all seeds) | 2261 |
| Cases (distinct seeds) | 253 |

Consistency checks on the given figures: 879 + 121 = 1000, and 100500 - 100248 + 1 = 253, which matches the seed range.

Filters: the same as the Phase 5 generator (`check_reply`, fiscal decision on the act, length, no repeated sentence, secret leak check).

## Rejection reasons

Rejection reasons as given in the stats file. The dominant reason is `ROOM_MISMATCH` with **1836** occurrences, which is a large share of all discarded attempts. This points at the lexical room check (see Limits), and the next batch should look at it before its own filters are tuned. Other reason counts were not given in the coordinator's facts and are not listed here.

## Kept with soft notes

These lines are in the batch and were kept. They are not removed by this card.

| Note | Lines |
| --- | --- |
| `SENHOR_OPENING` (reply opens with "Senhor") | 298 |
| `VOCATIVE_NOT_ALLOWED` (vocative breaks the persona's style rule) | 446 |

## Known limits

- `ROOM_MISMATCH` is the main filter cause (1836). It is a lexical check of rooms, so a high count can mean the check is strict, the teacher often names the wrong room, or both. Not measured here.
- 298 replies open with "Senhor". This is repetitive style, not a fact error.
- 446 replies use a vocative that breaks the persona's style rule. They are in the batch.
- The fact check is lexical (rooms and times), not semantic (ADR 0009).

## Not verified in this card

- The line count of the `.jsonl` (the coordinator reports 1000 rows; accepted is False on 121 of them). Compute it from the file.
- The sha256 of the `.jsonl` and of the `.stats.json`.
- The rejection reasons and kept counts against the file.
- Pipeline commit and generation RNG seed: not recorded.
- No overlap with batch 01 checked from the files, only by the coordinator.
- Founder acceptance of this batch: not stated in the facts given. Do not cite it as accepted until it is confirmed.
- A `merge_batches.py` run with batch 01 and this batch together (`--require-single-version`, no duplicate seeds).

## Reproduce

```
cd training_prep
python3 merge_batches.py batch_001_seeds100248_20261203-180033.jsonl --out merged.jsonl \
    --manifest merged.manifest.json --accepted-only --sft-out merged_sft.jsonl \
    --test-out merged_test.jsonl --test-fraction 0.05 --require-single-version
sha256sum batch_001_seeds100248_20261203-180033.jsonl
```
