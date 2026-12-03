# Dataset card: batch_001_seeds00000 (Phase 5, GPU teacher, first Q6_K batch, stopped run)

Marker: `SYNTHETIC`. Teacher-generated pairs from one batch. This card reports the batch and its limits, not a model result (CLAUDE.md rule 1).
Card version: 0.1. Every figure below was counted from the `.jsonl` file itself, because no `.stats.json` exists for this file. The run was stopped by the user, so the batch is incomplete at its end. Each count says how it was obtained.

## Origin

- File: `batch_001_seeds00000_20261202-171540.jsonl`. No `.stats.json` beside it (checked: the project folder has only the `.jsonl`).
- Project file: `/mnt/project-files/batch_001_seeds00000_20261202-171540.jsonl` (64,619,256 bytes).
- sha256: `b463ebed5ea78df6d3564a27ec542a8ff1d507f48641dadd19a723fafeeb753e` (computed from the file in this session).
- Cases: case seeds 0 to 3179 (3180 distinct seeds, all present). Last seed 3179 has 2 rows, so the run stopped during or just after that case. Seed 3178 has 5 rows.
- Teacher: Qwen/Qwen2.5-7B-Instruct-GGUF@bb5d59e (Q6_K GGUF, llama.cpp, gpu_layers=-1, threads=4, sampled t=0.8, top_p=0.9). Revision and licence: `docs/third_party.md`. The `teacher` field in each row carries the same string.
- Generator version (`pair_version`): 0.14 on all 12,742 rows (checked).
- Pipeline commit: not recorded in the file.
- Seed overlap with batch 01 (`seeds100248`) and with the `caso-aberto-cpu-progress` sample batch: not checked in this card (different seed range; no overlap by construction of the seed ranges, not verified by a file check).
- Founder acceptance of this batch: not stated. Do not cite it as accepted.

## Size and filters

| Item | Value | How obtained |
| --- | --- | --- |
| Rows in the file | 12,742 | counted, all lines parsed as JSON, 0 parse errors |
| Accepted (`accepted` = true) | 10,969 (86.1%) | counted |
| Rejected (`accepted` = false) | 1,773 (13.9%) | counted |
| Distinct `pair_id` | 12,742 | counted, 0 duplicates |
| Distinct seeds | 3,180 (0 to 3179) | counted |
| Seeds with no accepted row | 2 (seeds 2070, 2808) | counted |
| Rows per seed | 2 to 5 (seed 3179: 2 rows, the stop point) | counted |
| Accepted rows with distinct target line | 10,969 of 10,969 | counted, 0 duplicate accepted lines |
| Accepted rows with non-empty `issues` | 0 | counted |
| Speaker gender (accepted) | m 5,586; f 5,383 | counted |

Filters: the Phase 5 generator (`check_reply`, room, time, gender, vocative style, duplicate line, instruction echo, length). Rows in this file carry the issues they failed on in `issues`, and the attempts that led to them in `attempt_log`.

## Rejection reasons

Counted from the `issues` field of the 1,773 rejected rows. A row can carry more than one issue, so the sum (1,780) is larger than the row count.

| Issue | Rejected rows |
| --- | --- |
| `ROOM_MISMATCH` | 1,507 |
| `DUPLICATE_LINE` | 216 |
| `DETECTIVE_GENDER` | 19 |
| `TIME_MISSING` | 16 |
| `TOO_TERSE` | 9 |
| `FALSE_HISTORY` | 8 |
| `MODERN_SLANG` | 2 |
| `INSTRUCTION_ECHO` | 2 |
| `TIME_MISMATCH` | 1 |

Candidate-level counts from `attempt_log` (56,760 candidate entries; these include the candidates of accepted rows) are higher: `ROOM_MISMATCH` 23,567, `DUPLICATE_LINE` 7,756, `DETECTIVE_GENDER` 3,340. They show how often the verifier rejected a candidate, not how many rows were lost.

## Kept with soft notes

Counted from the final accepted attempt of each accepted row.

| Note | Accepted rows |
| --- | --- |
| `VOCATIVE_NOT_ALLOWED` (vocative against the persona's style rule) | 5,915 |
| `SENHOR_OPENING` (reply opens with "Senhor") | 3,652 |

Other counts from the file (accepted rows):

- Line starts with "Senhor": 3,676.
- Line contains "senhor" twice or more: 415.
- Line contains the glued token "essaqui" (a typo that the verifier does not flag): 206.
- Line contains a stage direction ("Risada", "Suspiro" or similar): 3.
- Line ends without sentence punctuation: 6.

## Sample review (30 accepted rows)

Method: one accepted row drawn at random inside each of 30 equal slices of the seed range (0 to 3179, about 106 seeds per slice). Random seed 20261203. Each row was read and checked by hand against the rules in the template. The file was not changed. The rules were checked as follows:

- **Room**: the room the reply names is in `allowed_facts`. Checked by hand on the sample and by a script on the whole file.
- **Time**: any HH:MM in the reply is in `allowed_facts`. Checked by hand and by a script on the whole file.
- **Gender**: self-reference forms (for example "tranquila" against "tranquilo") match `speaker_gender`. Checked by hand on the sample only. No script on the whole file.
- **Vocative**: the reply uses "senhor" or "senhora" as a vocative when `teacher_plan.vocative` is false. Checked by hand on the sample and by a script on the whole file.
- **Duplicate lines**: the reply repeats an accepted line or a sentence. Checked by script on the whole file (no duplicate accepted lines) and by hand on the sample.
- **Dialogue quality**: stage directions, typos, garbled phrases, grammar, doubled words. Checked by hand on the sample only.

Results on the 30 rows:

| Rule | Failures in sample | Notes |
| --- | --- | --- |
| Room | 0 of 30 (3 sample rows are lies, the room differs on purpose) | Whole file: 2 of 2,254 non-lie rows that name a room have a room not in `allowed_facts` (seed 254: "quarto 5" against "hall"; seed 3057: "quarto 5" against "quarto 3"). |
| Time | 0 of 30 | Whole file: 0 time mismatches on non-lie rows. |
| Gender | 0 of 30 | Sample only. |
| Vocative (plan says no vocative, yet "senhor" used as vocative) | 13 of 30 rows (13 of 20 rows where the plan says no vocative) | Whole file: 6,002 of 8,306 plan-no-vocative accepted rows use a vocative (72%). The 10 rows where the plan allows a vocative all use one. |
| Duplicate lines | 0 of 30 | Whole file: 0 duplicate accepted lines. |
| Dialogue quality | 6 of 30 | See below. |

Dialogue-quality failures in the sample (seeds):

- 18: "essaqui" (typo, joined word).
- 365: "Às 21:00, senhor, não estava em lugar nenhum" against `allowed_facts` "biblioteca às 21:00". The speaker is not lying (`is_lie` false), so the line contradicts the fact.
- 574: "não ajuda nenhuma" (agreement: "nenhum" with a masculine noun, or unclear referent).
- 823: "Senhor, estava na sala às 19:50. Senhor, agora..." (doubled vocative in one line).
- 2310: "Risada leve." (stage direction left in the spoken line).
- 2371: "onde estavam as 21:55" (garbled).

Whole-file counts for the same faults: "essaqui" 206 accepted; stage directions 3 accepted; double "senhor" 415 accepted. These were counted by regex, not read by hand, so they are upper estimates for the faults themselves.

Reading of the sample: the content checks (room, time, gender, duplicates) pass. The style and wording checks fail often: the vocative rule fails in 13 of 20 rows whose plan says no vocative (about 72% on the whole file), and a dialogue-quality fault appears in 6 of 30 rows (20%).

## Known limits

- The run was stopped by the user. Seed 3179 has 2 rows, so the last case is probably incomplete. The file has no stats file to confirm the target.
- `ROOM_MISMATCH` is the main filter cause (1,507 rejected rows). The verifier applies it to every row and does not exempt lies: 1,313 accepted rows with `is_lie` true name a room not in `allowed_facts`. Whether that is intended for lies is not stated in the card. This is a question for the verifier owner, not settled here.
- The fact check is lexical (rooms and times), not semantic (ADR 0009).
- The verifier does not catch "essaqui", stage directions, or doubled vocatives.

## Not verified in this card

- The gender rule on the whole file (only the sample was read).
- The dialogue-quality rule on the whole file (only the sample was read; the regex counts are estimates).
- Pipeline commit and the RNG seed for the run: not recorded.
- Founder acceptance of this batch.
- A `merge_batches.py` run with other batches, and the `--require-single-version` check (this card does not run it).

## Recommendation

**Usable with a filter.** The content checks pass (room on non-lie rows, time, duplicate lines, pair_id). The style and wording checks do not. Before training, the following filter is recommended:

1. Keep `accepted` = true rows only.
2. Drop rows with a stage direction ("Risada", "Suspiro", and similar).
3. Drop rows that contain "essaqui" (206).
4. Drop the 2 non-lie rows with a room not in `allowed_facts` (seeds 254 and 3057).
5. Drop rows with the garbled or contradictory fault type in the sample (for example seed 365), or accept that such rows carry some noise.
6. Keep the vocative and "Senhor" soft notes as metadata. Do not drop them without a decision, because dropping them would remove about 6,000 rows.
7. Drop seed 3179 (2 rows) because the run stopped there.

## Reproduce

```
sha256sum batch_001_seeds00000_20261202-171540.jsonl
wc -l batch_001_seeds00000_20261202-171540.jsonl
```

The counts were made with short Python scripts that read the file line by line (`json.loads` per line, then counts over `accepted`, `issues`, `seed`, `pair_id`, `teacher_plan`, `target`). The scripts were run in the session and are not in the repository.
