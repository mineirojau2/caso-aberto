#!/usr/bin/env python3
"""Training loop for the distilled micro-model (Fase 5), behind a plan and an approval gate.

What this script does, in order:

1. Validates the config with the same rules as ``caso_training.distill.train.TrainConfig``.
2. Checks the merged SFT file against its manifest from ``merge_batches.py``: sha256, record count,
   accepted-only merge, one generator version, no partial batch, held-out split equal to
   ``val_fraction``, and no held-out pair inside the training file.
3. Writes ``plan.json`` (marker ``PLAN_ONLY``) for review. Nothing is trained by this step.
4. Trains only with ``--execute`` AND a non-empty ``--approval-ref``, into a run folder whose
   name carries a marker (``SYNTHETIC``, ``SAMPLE`` or ``FULL``, rule 1). torch and transformers
   are imported only in that branch, so the plan and the tests run on the standard library alone.

Loss is computed on the assistant (teacher line) tokens only; prompt tokens are masked.
Pairs longer than ``max_seq_len`` tokens are dropped and counted, never truncated silently.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

SCRIPT_VERSION = "0.1"
ALLOWED_BASES = ("Qwen/Qwen2.5-0.5B-Instruct",)
RUN_MARKERS = ("SYNTHETIC", "SAMPLE", "FULL")
IGNORE_INDEX = -100
ROLES = ("system", "user", "assistant")


class PlanError(Exception):
    """A problem that stops the plan or the run; the message says what to fix."""


@dataclass(frozen=True)
class TrainConfig:
    base_model: str
    base_revision: str
    learning_rate: float
    epochs: int
    batch_size: int
    max_seq_len: int
    seed: int
    dataset: str
    val_fraction: float

    def validate(self) -> list[str]:
        errors: list[str] = []
        if self.base_model not in ALLOWED_BASES:
            errors.append(f"base_model {self.base_model!r} is not on the approved list")
        if len(self.base_revision) != 40:
            errors.append("base_revision must be a full 40-character commit")
        if not 0 < self.learning_rate < 1:
            errors.append("learning_rate must be in (0, 1)")
        if self.epochs < 1 or self.batch_size < 1 or self.max_seq_len < 16:
            errors.append("epochs, batch_size and max_seq_len are out of range")
        if not 0 < self.val_fraction < 0.5:
            errors.append("val_fraction must be in (0, 0.5)")
        return errors


def load_config(path: Path) -> TrainConfig:
    raw: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    fields = set(TrainConfig.__dataclass_fields__)
    unknown, missing = sorted(set(raw) - fields), sorted(fields - set(raw))
    if unknown or missing:
        raise PlanError(f"config keys differ: unknown {unknown}, missing {missing}")
    config = TrainConfig(**raw)
    errors = config.validate()
    if errors:
        raise PlanError("; ".join(errors))
    return config


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, start=1):
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except ValueError as exc:
                raise PlanError(f"{path.name}:{lineno}: not valid JSON ({exc})") from exc
    return records


def check_sft_record(record: dict[str, Any], where: str) -> list[str]:
    """Chat record: at least one prompt message, then the assistant teacher line last."""
    messages = record.get("messages")
    if not record.get("pair_id") or record.get("sft_version") is None:
        return [f"{where}: missing pair_id or sft_version"]
    if not isinstance(messages, list) or len(messages) < 2:
        return [f"{where}: messages must hold a prompt and a target"]
    errors = []
    if any(not isinstance(m, dict) or m.get("role") not in ROLES for m in messages):
        errors.append(f"{where}: message with an unknown role")
    last = messages[-1]
    if not isinstance(last, dict) or last.get("role") != "assistant" or not str(last.get("content", "")).strip():
        errors.append(f"{where}: last message must be a non-empty assistant target")
    return errors


def check_inputs(
    config: TrainConfig,
    manifest: dict[str, Any],
    sft_path: Path,
    sft_records: list[dict[str, Any]],
    test_path: Path,
    test_records: list[dict[str, Any]],
) -> list[str]:
    errors: list[str] = []
    opts = manifest.get("options", {})
    if not opts.get("accepted_only"):
        errors.append("the merge was not run with --accepted-only")
    if abs(float(opts.get("test_fraction", -1.0)) - config.val_fraction) > 1e-12:
        errors.append("manifest test_fraction differs from the config val_fraction")
    if len(manifest.get("written_pair_versions", [])) != 1:
        errors.append("the merged set mixes generator versions")
    for src in manifest.get("sources", []):
        if src.get("partial_tail_skipped"):
            errors.append(f"{src.get('file')}: batch was still being written (partial last line skipped)")
    if not manifest.get("teacher_approval"):
        errors.append("manifest has no teacher_approval: merge with --teacher-approval")
    sft_meta, test_meta = manifest.get("sft"), manifest.get("test")
    if not sft_meta or not test_meta:
        return errors + ["manifest has no sft or test output: merge with --sft-out and --test-out"]
    if sha256_file(sft_path) != sft_meta["sha256"]:
        errors.append("sft file sha256 differs from the manifest")
    if len(sft_records) != sft_meta["records"]:
        errors.append("sft record count differs from the manifest")
    if sha256_file(test_path) != test_meta["sha256"]:
        errors.append("test file sha256 differs from the manifest")
    if len(test_records) != test_meta["records"]:
        errors.append("test record count differs from the manifest")
    train_ids = [r.get("pair_id") for r in sft_records]
    if len(set(train_ids)) != len(train_ids):
        errors.append("training file repeats a pair_id")
    overlap = set(train_ids) & {r.get("pair_id") for r in test_records}
    if overlap:
        errors.append(f"{len(overlap)} held-out pairs also appear in the training file")
    return errors


def build_plan(config: TrainConfig, inputs: dict[str, Any], counts: dict[str, int], errors: list[str]) -> dict[str, Any]:
    return {
        "marker": "PLAN_ONLY",
        "script_version": SCRIPT_VERSION,
        "config": asdict(config),
        "inputs": inputs,
        "counts": counts,
        "errors": errors,
        "ready_to_execute": not errors,
        "status": "plan only: nothing trained, no weights downloaded; needs --execute and --approval-ref",
    }


# ---- pure tokenisation and batching (no torch needed; tested with a fake tokenizer) ----

def render_prompt(tokenizer: Any, messages: list[dict[str, Any]]) -> str:
    if not hasattr(tokenizer, "apply_chat_template"):
        raise PlanError("tokenizer has no chat template")
    return tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)


def encode_example(tokenizer: Any, messages: list[dict[str, Any]], max_seq_len: int) -> tuple[list[int], list[int]] | None:
    """Token ids and labels for one record. Labels are IGNORE_INDEX on the prompt. None if too long."""
    prompt_ids = tokenizer.encode(render_prompt(tokenizer, messages[:-1]), add_special_tokens=False)
    target_ids = tokenizer.encode(str(messages[-1]["content"]), add_special_tokens=False) + [tokenizer.eos_token_id]
    ids = prompt_ids + target_ids
    if len(ids) > max_seq_len:
        return None
    return ids, [IGNORE_INDEX] * len(prompt_ids) + target_ids


def encode_dataset(tokenizer: Any, records: list[dict[str, Any]], max_seq_len: int) -> tuple[list[tuple[list[int], list[int]]], int]:
    examples, too_long = [], 0
    for record in records:
        encoded = encode_example(tokenizer, record["messages"], max_seq_len)
        if encoded is None:
            too_long += 1
        else:
            examples.append(encoded)
    return examples, too_long


def iterate_batches(n: int, batch_size: int, seed: int, epoch: int) -> list[list[int]]:
    """Indices of each batch for one epoch. Deterministic for a given seed and epoch."""
    order = list(range(n))
    random.Random(seed * 1000 + epoch).shuffle(order)
    return [order[i : i + batch_size] for i in range(0, n, batch_size)]


def collate(examples: list[tuple[list[int], list[int]]], pad_id: int) -> dict[str, list[list[int]]]:
    width = max(len(ids) for ids, _ in examples)
    return {
        "input_ids": [ids + [pad_id] * (width - len(ids)) for ids, _ in examples],
        "labels": [labels + [IGNORE_INDEX] * (width - len(labels)) for _, labels in examples],
        "attention_mask": [[1] * len(ids) + [0] * (width - len(ids)) for ids, _ in examples],
    }


# ---- the loop itself: imported and run only after the gate ----

def pick_device() -> str:
    import torch

    return "cuda" if torch.cuda.is_available() else "cpu"


def loss_on_targets(model: Any, batch: dict[str, Any]) -> Any:
    """Same mean loss as ``model(**batch).loss``, computed only where the label is a target token.

    Prompt positions have label -100 and never enter the loss, so their vocabulary logits are not
    needed. Skipping them gives the same value and avoids a (sequence x ~152k) logits tensor.
    """
    import torch.nn.functional as F

    out = model.model(input_ids=batch["input_ids"], attention_mask=batch["attention_mask"])
    hidden = out.last_hidden_state[:, :-1, :]
    targets = batch["labels"][:, 1:]
    mask = targets != IGNORE_INDEX
    logits = model.lm_head(hidden[mask]).float()
    return F.cross_entropy(logits, targets[mask])


def chunks(indices: list[int], size: int) -> list[list[int]]:
    return [indices[i : i + size] for i in range(0, len(indices), size)]


def total_steps_for(config: TrainConfig, n_train: int, max_steps: int = 0) -> int:
    per_epoch = -(-n_train // config.batch_size)  # ceiling division
    total = config.epochs * per_epoch
    return min(total, max_steps) if max_steps else total


def train(
    config: TrainConfig,
    tokenizer: Any,
    train_ex: list,
    test_ex: list,
    out_dir: Path,
    *,
    device: str,
    micro_batch: int = 4,
    max_steps: int = 0,
    optimizer_name: str = "adamw",
    grad_checkpointing: bool = False,
) -> dict[str, Any]:
    """Run the loop. Writes progress.jsonl and status.json; honours PAUSE and STOP files.

    One optimizer step uses ``batch_size`` examples, computed in micro-batches of ``micro_batch``
    to fit in memory. Each micro-batch loss is weighted by its share of the examples, so the step
    loss is the example-weighted mean of the micro-batch token means (not an exact token mean).
    """
    import contextlib
    import time

    import torch
    from transformers import AutoModelForCausalLM

    from progress_status import EventLog, control_requested, write_status

    torch.manual_seed(config.seed)
    model = AutoModelForCausalLM.from_pretrained(config.base_model, revision=config.base_revision).to(device)
    if grad_checkpointing:
        # Recompute activations in the backward pass: same maths, about 30% slower, much less memory.
        model.gradient_checkpointing_enable()
        model.config.use_cache = False
    if optimizer_name == "adamw8bit":
        import bitsandbytes as bnb  # 8-bit optimizer state: about 2 GB less than fp32 AdamW for this model

        optimizer = bnb.optim.AdamW8bit(model.parameters(), lr=config.learning_rate)
    else:
        optimizer = torch.optim.AdamW(model.parameters(), lr=config.learning_rate)
    pad_id = tokenizer.pad_token_id if tokenizer.pad_token_id is not None else tokenizer.eos_token_id
    amp = (
        torch.autocast("cuda", dtype=torch.bfloat16) if device == "cuda" else contextlib.nullcontext()
    )
    if (out_dir / "progress.jsonl").exists():
        raise PlanError(f"{out_dir.name} already has progress.jsonl; use a new run folder")
    events = EventLog(out_dir / "progress.jsonl")
    total = total_steps_for(config, len(train_ex), max_steps)
    started = time.time()

    def gpu_mem() -> float | None:
        return round(torch.cuda.max_memory_allocated() / 2**30, 3) if device == "cuda" else None

    def to_tensors(indices: list[int], source: list) -> dict[str, Any]:
        batch = collate([source[i] for i in indices], pad_id)
        return {k: torch.tensor(v, device=device) for k, v in batch.items()}

    def evaluate() -> float | None:
        if not test_ex:
            return None
        model.eval()
        total_loss = 0.0
        with torch.no_grad(), amp:
            for indices in iterate_batches(len(test_ex), config.batch_size, config.seed, 0):
                for part in chunks(indices, micro_batch):
                    total_loss += float(loss_on_targets(model, to_tensors(part, test_ex))) * len(part)
        model.train()
        return total_loss / len(test_ex)  # example-weighted mean over one pass of the test set

    def save(tag: str) -> str:
        path = out_dir / tag
        model.save_pretrained(path)
        tokenizer.save_pretrained(path)
        events.write({"type": "checkpoint", "path": path.name, "step": step})
        return path.name

    def status(state: str, epoch: int) -> None:
        write_status(
            out_dir,
            state=state,
            step=step,
            total_steps=total,
            epoch=epoch,
            elapsed_s=round(time.time() - started, 1),
            device=device,
        )

    step = 0
    history: list[dict[str, Any]] = []
    initial_test = evaluate()
    events.write({"type": "eval", "step": 0, "epoch": 0, "test_loss": initial_test, "elapsed_s": 0.0})
    status("running", 0)
    stopped = False
    epoch = 0
    for epoch in range(1, config.epochs + 1):
        if step >= total or stopped:
            break
        model.train()
        for indices in iterate_batches(len(train_ex), config.batch_size, config.seed, epoch - 1):
            control = control_requested(out_dir)
            while control == "pause":
                status("paused", epoch)
                time.sleep(2)
                control = control_requested(out_dir)
            if control == "stop":
                stopped = True
                break
            step_started = time.time()
            optimizer.zero_grad(set_to_none=True)
            loss_value = 0.0
            for part in chunks(indices, micro_batch):
                with amp:
                    loss = loss_on_targets(model, to_tensors(part, train_ex))
                (loss * len(part) / len(indices)).backward()
                loss_value += float(loss.detach()) * len(part) / len(indices)
            optimizer.step()
            step += 1
            events.write(
                {
                    "type": "train",
                    "step": step,
                    "epoch": epoch,
                    "loss": loss_value,
                    "lr": config.learning_rate,
                    "step_s": round(time.time() - step_started, 3),
                    "elapsed_s": round(time.time() - started, 1),
                    "gpu_mem_gb": gpu_mem(),
                }
            )
            status("running", epoch)
            if step >= total:
                break
        if stopped:
            break
        test_loss = evaluate()
        history.append({"epoch": epoch, "step": step, "test_loss": test_loss})
        events.write({"type": "eval", "step": step, "epoch": epoch, "test_loss": test_loss, "elapsed_s": round(time.time() - started, 1)})
        save(f"checkpoint_epoch_{epoch}")
    if stopped:
        save(f"checkpoint_stop_step_{step}")
    final_test = history[-1]["test_loss"] if history and not stopped else None
    status("stopped" if stopped else "finished", epoch)
    return {
        "steps_done": step,
        "steps_planned": total,
        "stopped_early": stopped,
        "initial_test_loss": initial_test,
        "final_test_loss": final_test,
        "epochs": history,
        "elapsed_s": round(time.time() - started, 1),
        "device": device,
        "micro_batch": micro_batch,
    }


def execute(
    config: TrainConfig,
    plan: dict[str, Any],
    sft_records: list,
    test_records: list,
    out_dir: Path,
    approval_ref: str,
    *,
    device: str,
    micro_batch: int,
    max_steps: int,
    optimizer_name: str = "adamw",
    grad_checkpointing: bool = False,
) -> dict[str, Any]:
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(config.base_model, revision=config.base_revision)
    train_ex, train_too_long = encode_dataset(tokenizer, sft_records, config.max_seq_len)
    test_ex, test_too_long = encode_dataset(tokenizer, test_records, config.max_seq_len)
    if not train_ex:
        raise PlanError("no training example fits max_seq_len")
    summary = train(
        config, tokenizer, train_ex, test_ex, out_dir, device=device, micro_batch=micro_batch, max_steps=max_steps,
        optimizer_name=optimizer_name,
        grad_checkpointing=grad_checkpointing,
    )
    run = {
        "marker": out_dir.name,
        "approval_ref": approval_ref,
        "script_version": SCRIPT_VERSION,
        "plan_marker": plan["marker"],
        "examples": {"train": len(train_ex), "test": len(test_ex), "train_too_long": train_too_long, "test_too_long": test_too_long},
        "summary": summary,
    }
    (out_dir / "run.json").write_text(json.dumps(run, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return run


def run(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    sft_records = read_jsonl(args.sft)
    test_records = read_jsonl(args.test)
    errors: list[str] = []
    for i, record in enumerate(sft_records, start=1):
        errors += check_sft_record(record, f"{args.sft.name}:{i}")
    errors += check_inputs(config, manifest, args.sft, sft_records, args.test, test_records)
    inputs = {
        "sft": {"file": args.sft.name, "sha256": sha256_file(args.sft), "records": len(sft_records)},
        "test": {"file": args.test.name, "sha256": sha256_file(args.test), "records": len(test_records)},
        "manifest": {"file": args.manifest.name, "sha256": sha256_file(args.manifest)},
    }
    counts = {
        "train_records": len(sft_records),
        "test_records": len(test_records),
        "test_share_x1000": round(1000 * len(test_records) / max(1, len(sft_records) + len(test_records))),
        "steps_planned": total_steps_for(config, len(sft_records), getattr(args, "max_steps", 0)),
    }
    plan = build_plan(config, inputs, counts, errors)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if not args.execute:
        print(f"plan written: {len(errors)} problem(s); train {counts['train_records']}, test {counts['test_records']}, steps {counts['steps_planned']}")
        for err in errors:
            print(f"  - {err}")
        return 0 if not errors else 2
    if errors:
        raise PlanError("the plan has problems; fix them before executing")
    if not args.approval_ref.strip():
        raise PlanError("--execute needs --approval-ref (the approval given for this run)")
    if not any(marker in args.out_dir.name for marker in RUN_MARKERS):
        raise PlanError(f"the run folder name must contain one of {', '.join(RUN_MARKERS)}")
    device = getattr(args, "device", "auto")
    device = device if device != "auto" else pick_device()
    run_record = execute(
        config,
        plan,
        sft_records,
        test_records,
        args.out_dir,
        args.approval_ref.strip(),
        device=device,
        micro_batch=getattr(args, "micro_batch", 4),
        max_steps=getattr(args, "max_steps", 0),
        optimizer_name=getattr(args, "optimizer", "adamw"),
        grad_checkpointing=getattr(args, "grad_checkpointing", False),
    )
    summary = run_record["summary"]
    print(f"run {summary['steps_done']}/{summary['steps_planned']} steps on {device} in {summary['elapsed_s']} s; state in {args.out_dir.name}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Plan, then (with approval) train the distilled micro-model.")
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--sft", required=True, type=Path, help="merged SFT jsonl from merge_batches.py --sft-out")
    parser.add_argument("--manifest", required=True, type=Path, help="manifest from merge_batches.py")
    parser.add_argument("--test", required=True, type=Path, help="held-out pairs from merge_batches.py --test-out")
    parser.add_argument("--out-dir", required=True, type=Path, help="run folder; name must carry SYNTHETIC, SAMPLE or FULL to execute")
    parser.add_argument("--execute", action="store_true", help="train for real (needs --approval-ref)")
    parser.add_argument("--approval-ref", default="", help="reference of the approval given for this run")
    parser.add_argument("--device", default="auto", choices=("auto", "cuda", "cpu"))
    parser.add_argument("--micro-batch", type=int, default=4, help="examples per forward pass inside one optimizer step")
    parser.add_argument("--optimizer", default="adamw", choices=("adamw", "adamw8bit"), help="adamw8bit needs bitsandbytes")
    parser.add_argument("--grad-checkpointing", action="store_true", help="recompute activations to save GPU memory (same maths)")
    parser.add_argument("--max-steps", type=int, default=0, help="stop after this many optimizer steps (0 = the full plan); for timing tests")
    args = parser.parse_args(argv)
    try:
        return run(args)
    except PlanError as exc:
        print(f"stopped: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
