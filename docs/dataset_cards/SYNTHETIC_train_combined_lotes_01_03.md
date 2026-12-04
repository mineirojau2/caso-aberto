# Dataset card: train_combined_seeds0_to_100500 (Phase 5, combined lotes 01 and 03 with older batch)

Marker: `SYNTHETIC`. Teacher-generated pairs, merged from three sources. This card reports the file and its limits, not a model result (CLAUDE.md rule 1).
Card version: 0.1. Counts below were computed from the combined `.jsonl` and its `.stats.json` (sha256 checked, see "Origin"). The raw batch files for lotes 01 and 03 were not re-read for this card; their figures come from the stats file.

## Origin

- File: `train_combined_seeds0_to_100500.jsonl` (with `train_combined_seeds0_to_100500.stats.json` beside it).
- Folder on the project: `train_combined_lotes_01_03/`.
- Cases: 3677 distinct case seeds, between 0 and 100500. Not every seed in that range is present; the stats file does not list the missing seeds.
- Sources, in the order they were merged:

| Source | File (sha256) | Rows read | Rows in output | Cases in output |
| --- | --- | --- | --- | --- |
| `older` | `batch_001_seeds00000_20261202-171540.jsonl` (`b463ebed…eb753e`), filtered to `train_filtered_seeds00000.jsonl` (`b0377309…8868e9`) | 12742 raw, 10969 accepted | 10747 | 3176 |
| `batch_01_seeds100000_100247` | `batch_001_seeds100000_20261203-114654.jsonl` (`44a7968f…c47ba`) | 1000 | 858 | 248 |
| `batch_03_seeds100248_100500` | `batch_001_seeds100248_20261203-180033.jsonl` (`4e084369…c61ba`) | 1000 | 853 | 253 |

- Teacher: `Qwen/Qwen2.5-7B-Instruct-GGUF@bb5d59e` (Q6_K GGUF, llama.cpp, gpu_layers=-1, sampled t=0.8, top_p=0.9, seed per line). Revision and licence: `docs/third_party.md`. The teacher field is the same on every row.
- Generator version (`pair_version`): 0.14 on all 12458 rows (single version).
- Pipeline commit: not recorded. Generation RNG seed: not recorded beyond the per-line seed in the teacher field.

## Output file

| Item | Value |
| --- | --- |
| Rows | 12458 |
| Cases (distinct `case_id`, distinct seeds) | 3677 |
| Seed min / max | 0 / 100500 |
| Rows per case | 1 to 5 (3 is most common: 1376 cases; 84 cases have 1 row) |
| `accepted` true | 12458 (100%). No rejected row is in the file. |
| Duplicate `pair_id` in output | 0 |
| Seed overlap between the three sources | 0 (checked in the stats file, both older vs. the two new batches and the two new batches against each other) |
| Seed 3179 rows | 0 |
| Speakers | nilo 1638, tito 1603, bento 1556, rosa 1551, celia 1542, ary 1541, ines 1526, lia 1501 |
| Attempts per row | 1: 10188, 2: 1692, 3: 578 |
| File size | 60,261,957 bytes |
| sha256 (`.jsonl`) | `e2e6e0419adfd1be8de19711bf3bf5064b71b11f4e74f84850f7fc966d03bd82` |
| sha256 (`.stats.json`) | `124cc112fb76995981cd05bcaa54e5d14c90628b3bff0746f35543bf5a8925f1` |

Row arithmetic: older 10747 + batch 01 858 + batch 03 853 = 12458. Case arithmetic: 3176 + 248 + 253 = 3677.

## Filters applied

Filters are the same as in the Phase 5 generator and the earlier batch cards. Removed rows are counted from the source files, not from the output.

| Filter | Older (from accepted 10969) | Batch 01 (from accepted 879) | Batch 03 (from accepted 879) |
| --- | --- | --- | --- |
| `stage_direction` | 12 | 0 | 3 |
| `essaqui` | 206 | 21 | 23 |
| `room_outside_facts` | 2 | 0 | 0 |
| `seed_3179` | 2 | 0 | 0 |
| Total removed | 222 | 21 | 26 |

Total removed from accepted rows: 269 (12727 accepted in the three sources, 12458 in the output).

Batch 01 and batch 03 were also checked for the `pair_id` duplicates (0 in both inputs) and for the seed 3179 (0 in both inputs).

## Soft notes kept in the file

These rows are in the file and were kept. They are not removed by this card.

| Note | Batch 01 | Batch 03 | Total |
| --- | --- | --- | --- |
| `senhor_opening_kept` (reply opens with "Senhor") | 288 | 292 | 580 |
| `senhor_vocative_kept` (vocative breaks the persona's style rule) | 697 | 676 | 1373 |

The older batch has no `.stats.json`, so its soft-note counts are not given here.

## Open items

- **Room rule for quarto 10 and above is not applied.** The user chose to skip this rule. Rows that name a room numbered 10 or above are kept without that check, so a wrong room in those rows is not caught. How many rows are affected was not counted for this card.
- `ROOM_MISMATCH` is still the largest rejection cause in the batch cards (1836 in batch 03). It is a lexical check and was not measured here.
- 580 replies open with "Senhor". 1373 use a vocative that breaks the persona's style rule. This is repetitive style, not a fact error. They are kept.
- The fact check is lexical (rooms and times), not semantic (ADR 0009).
- The older batch has no `.stats.json`. Its counts come from the filtered file and the earlier card, not from a stats file.
- The combined file is not reviewed by a person. Founder acceptance of this file is not stated. Do not cite it as accepted until it is confirmed.
- The split into train and validation is a separate step (see the split stats file). This card is for the combined file only.

## Not verified in this card

- The sha256 of the raw batch files for lotes 01 and 03 was taken from their stats files, not recomputed from the raw files on the GPU PC.
- The older raw file was not re-run through the filters here; the stats file says re-running them reproduces `train_filtered_seeds00000.jsonl` byte for byte.
- Pipeline commit and generation RNG seed: not recorded.

## Reproduce

The combined file was made by `combine.py` and `filter_batches.py` in `train_combined_lotes_01_03/scripts/` in the project folder. Those scripts are not in this repository and were not re-run for this card. To check the file itself:

```
sha256sum train_combined_seeds0_to_100500.jsonl train_combined_seeds0_to_100500.stats.json
```
