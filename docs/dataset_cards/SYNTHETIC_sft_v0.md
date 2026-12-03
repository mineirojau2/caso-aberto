# Dataset card: sft_v0

Marker: `SYNTHETIC`. Teacher-generated pairs; this card reports the pipeline, not a model result (CLAUDE.md rule 1).
Card version: 0.1. Generated from the merge manifest; the manifest sha256 is `5e401349bc78`.

## Origin

- Cases: Phase 3 generator, 3178 case seeds kept after dedup; verifier pass rate: not in the .stats.json files.
- Source batches: 1 file(s), listed below.
- Teacher: Qwen/Qwen2.5-7B-Instruct-GGUF@bb5d59e (Q6_K GGUF, llama.cpp, gpu_layers=-1, threads=4, sampled t=0.8 top_p=0.9, seed per line). Pinned revision and licence: see `docs/third_party.md`.
- Teacher approval: provado pelo fundador, em 03/12/2026, professor Q6_K.
- Generator version (`pair_version`): 0.14.
- Pipeline commit: not recorded (worktree wt-mc00zf-port, pair_version 0.14). Generation RNG seed: not recorded.

| File | Records | sha256 | pair_version | teacher |
| --- | --- | --- | --- | --- |
| `batch_001_seeds00000_20261202-171540.jsonl` | 12742 | `b463ebed5ea7` | 0.14 | Qwen/Qwen2.5-7B-Instruct-GGUF@bb5d59e (Q6_K GGUF, llama.cpp, gpu_layers=-1, threads=4, sampled t=0.8 top_p=0.9, seed per line) |

## Size and filters

| Item | Value |
| --- | --- |
| Pair records read (before dedup) | 12742 |
| Duplicates dropped, key (seed, speaker) | 0 |
| Unique pairs written | 10969 |
| Accepted among written | 10969 (100.0%) |
| Rejected pairs left out of the training set | 1773 |
| Partial last lines skipped | 0 |
| Train records (SFT, accepted only) | 10431 |
| Held-out test pairs (5%, by case seed) | 538 pairs, 153 seeds |

Rejections by reason (rows in the batch files given, before dedup): ROOM_MISMATCH: 1507; DUPLICATE_LINE: 216; DETECTIVE_GENDER: 19; TIME_MISSING: 16; TOO_TERSE: 9; FALSE_HISTORY: 8; MODERN_SLANG: 2; INSTRUCTION_ECHO: 2; TIME_MISMATCH: 1.

Training set: accepted pairs only, from the train split. The test split is written to its own file and never enters training; the split is by case seed, so every suspect of one case is on the same side. Training records are chat format (`caso_training.distill.format`), assistant = teacher line.

Filters: fiscal decision on the act, `check_reply` (rooms, times, length, persona), minimum words, not cut off, no repeated sentence, no question in a statement act, secret leak check (see `training/caso_training/data_gen/filters.py`).

## Limits

- The fact check is a lexical check of rooms and times, not a check of meaning or negation (ADR 0009).
- Character sheets come from placeholder pools (`data_gen/sheets.py`), not from Fase 7 character work.
- Human review: accepted as the first version (v0) by the founder (Wagner), 2026-12-03. Known limits, from the 50 samples in `samples.md` (greedy decoding): answers repeat; some lines do not make sense (e.g. "é como tentar pegar um sapo na chuvinha"); "Senhor" appears too often; in some cases the act (e.g. stay vague) is not followed.
- The split is by seed only; near-duplicate text across seeds is not measured.

## Reproduce

```
cd training_prep
python3 merge_batches.py batch_001_seeds00000_20261202-171540.jsonl --out merged.jsonl \
    --manifest merged.manifest.json --accepted-only --sft-out merged_sft.jsonl \
    --test-out merged_test.jsonl --test-fraction 0.05 --require-single-version
```

## Training run (v0)

- Base: `Qwen/Qwen2.5-0.5B-Instruct`, revision `7ae5576` (`docs/third_party.md`).
- Config (`training_prep/sft_v0_config.proposal.json`): learning rate 2e-5, 2 epochs, batch 16 (micro-batch 1), max_seq_len 1024, seed 20261203, AdamW 8-bit (bitsandbytes), gradient checkpointing, bf16 autocast on CUDA.
- Data: 10,431 training pairs and 538 held-out pairs (5%, split by case seed). No pair dropped for length.
- Device: NVIDIA RTX 4060 (8 GB). 1,304 optimizer steps. Step time about 3.4 s in the first steps; peak PyTorch memory 5.72 GB in those steps.
- Test loss (538 held-out pairs, the teacher's reply as target, mean per example): epoch 1 **1.0255**, epoch 2 **0.9961**. Measured by `training_prep/eval_samples.py`.
- Training loss at the last step: 0.84 (one step, noisy).
- The test loss in `run.json` is invalid and must not be cited: epoch 1 **3.5476**, epoch 2 **3.7750** (initial **3.1513**). The test file kept the teacher's reply in `target`, and the run scored the last user message. Fixed by `to_chat_record` in `distill_train.py`; the numbers above (1.0255 and 0.9961) come from the corrected measure in `eval_samples.py`.
- Run folder: `models/SYNTHETIC_sft_v0_gpu_full/` (weights and checkpoints, outside git). Weights confirmed on the founder's PC, 2026-12-03: `checkpoint_epoch_1/model.safetensors` and `checkpoint_epoch_2/model.safetensors` (about 1.98 GB each), with the tokenizer files of each epoch. Not committed. Samples: `samples.md`, 50 pairs, checkpoint `checkpoint_epoch_2`.

## Notes

- Character sheets: CharacterSheet schema 0.1 with the gender field (m or f), in schemas/remaining.schema.json; gender is a fictional design choice set for the Fase 5 data (founder confirmed in thread).
