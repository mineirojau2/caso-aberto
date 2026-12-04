# Plan: a 7B teacher trains a small model for the phone

Status: plan and first step (PR, not merged). Everything below runs on Wagner's PC, with the local GPU. Nothing runs in the cloud, and no external API is used.

## Decisions

| Item | Choice | Why | Licence (source) |
| --- | --- | --- | --- |
| Teacher (7B, offline, on the PC) | Qwen2.5-7B-Instruct, GGUF Q6_K, repo `Qwen/Qwen2.5-7B-Instruct-GGUF` at commit `bb5d59e`. Wagner already has it saved on the PC, so nothing is downloaded again. | Already approved by Wagner on 2026-12-02 and used for the existing batches. Same family and tokenizer as the student, so the chat template matches. | Apache License 2.0, read at source (`docs/third_party.md`). No output-use clause. |
| Student (the phone model) | Qwen2.5-0.5B-Instruct | Already the Boca v0 base. It runs on the phone as GGUF through llama.cpp. | Apache License 2.0 |
| Not used | 7B on the phone (too large for the 4 GB target); OLMo 2 7B (different tokenizer, no gain for now); Qwen2.5-72B (Qwen licence with a notice clause) | | |

The 7B model is the teacher only. The phone runs the 0.5B student.

## Pipeline

1. **Screen teacher answers (this PR, done).** `training/caso_training/distill_screen/screen.py` keeps only answers that pass the existing checks: room, time, length, persona break ("Como uma IA"), and exact duplicates. It writes accepted and rejected files and a manifest, with the `SYNTHETIC` marker in every name. It loads no model and does text checks only, so it does not use the GPU. Every model step (teacher, generation, training, export, evaluation) runs on the PC's GPU, and nothing runs in the cloud.
2. **Generate teacher answers to case questions (on the PC GPU).** `caso_training/free_gen`: the approved Q6_K teacher through llama-cpp-python, every layer on the GPU. Each line goes through the same checks as the text loop, then through the screen of step 1. Built in its own PR; the founder runs it on the PC.
3. **Merge and split by case.** `training_prep/merge_batches.py` and `split_train_screen.py`, as already used for the interrogation batches. Never reuse outputs of `SYNTHETIC_sft_v0_gpu_full` as teacher data, because they repeat stock phrases.
4. **Fine-tune the 0.5B student on the GPU.** `training_prep/distill_train.py`, which writes a plan first and trains only with `--execute --approval-ref`.
5. **Export to the phone.** Merge the weights, convert to GGUF with llama.cpp, quantise to Q4_K_M, and record sha256. This step is not in the repository yet. llama.cpp must be recorded in `docs/third_party.md` before use.
6. **Evaluate.** The same text-loop metrics as Boca v0 on held-out case seeds, against the base 0.5B and against `SYNTHETIC_sft_v0`. Then a hand review of a sample, and a device run for latency and memory (pending, needs the phone).

## Commands (Wagner's PC)

Step 1 (ready now; replace the paths):

```
cd training
uv run python -m caso_training.distill_screen.screen <CAMINHO_DO_JSONL_DE_RESPOSTAS> --out-dir <PASTA_DE_SAIDA> --marker SYNTHETIC
```

Step 3 (existing tools, unchanged):

```
cd training_prep
python3 merge_batches.py <LOTE.jsonl> --out merged.jsonl --manifest merged.manifest.json --accepted-only --sft-out merged_sft.jsonl --test-out merged_test.jsonl --test-fraction 0.05 --require-single-version
```

Step 4 (plans only without `--execute`; training needs a human approval reference):

```
cd training_prep
python3 distill_train.py --config <CONFIG.json> --sft merged_sft.jsonl --manifest merged.manifest.json --test merged_test.jsonl --out-dir runs/SYNTHETIC_<NOME>
python3 distill_train.py ... --execute --approval-ref <REF_DO_FUNDADOR>
```

The 7B model folder on the PC is still unknown. Wagner has been asked for the exact path. Until he answers, the commands above use the placeholder `C:\Users\ps3le\.gemini\antigravity\scratch\caso-aberto\wt-mc00zf-port\training\models`.

## Success criteria (CLAUDE.md section 2.4)

- Accepted rate from the screen, and zero factual contradictions per case (`ROOM_*` and `TIME_*` codes).
- Fidelity to the act and persona consistency on held-out seeds, against the baseline.
- Latency, memory and battery on a physical phone. Pending.

## Risks

- The lexical room and time check does not understand meaning or negation (ADR 0009).
- The teacher repeats itself. Duplicates are screened, but near-duplicates are not measured.
- The "senhor" overuse seen in the last run must be checked in the training data.
- The approval for step 2's output and for each training run must be recorded (CLAUDE.md rule 10).

## Notes for the reviewer

- `main` has its own `caso_training/free_dialogue` package (the tkinter session screen and the auto screen). This PR does not touch it. The screen for teacher answers lives in `caso_training/distill_screen`, to keep both apart.
- `training_prep/distill_train.py` imports `caso_training.distill`, which is not in this branch. It lives in other worktrees. That needs to be merged before step 4 runs from this repository.
