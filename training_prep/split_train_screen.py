#!/usr/bin/env python3
"""Windows screen to start the Phase 5 distillation on the by-case split of the combined lotes (Fase 5).

Same pattern as gpu_batch_screen.py: the window shows every input and setting, a timer and the
progress of the run, and a Start button. Opening the window trains nothing. It only reads the
split files and checks their SHA-256 against split_stats.json. Only the Start button (after a
confirmation) prepares the run folder and starts distill_train.py with --execute.

What Start does, in order:
  1. Checks again that the train and validation files still match split_stats.json (SHA-256 and counts).
  2. Creates a NEW run folder (missing or empty; the name must carry the marker SYNTHETIC).
  3. Writes the chat-format training file (same record as merge_batches.py --sft-out), the
     validation file in the same chat format (distill_train.py reads the last message of each
     record as the target), a manifest with the fields distill_train.py checks, and the training
     config (the nine TrainConfig fields only).
  4. Runs distill_train.py --execute --approval-ref ... in the training_prep folder. That script
     checks the inputs again, writes plan.json, then trains into the run folder.

Usage (PowerShell, from training_prep/; the Python must have torch and transformers on the GPU PC):

    python split_train_screen.py --train "C:\\...\\split_by_case_seed20261203\\train_combined_seeds0_to_100500.train.jsonl" `
        --validation "C:\\...\\split_by_case_seed20261203\\train_combined_seeds0_to_100500.validation.jsonl" `
        --split-stats "C:\\...\\split_by_case_seed20261203\\split_stats.json" `
        --out-dir "C:\\...\\models\\SYNTHETIC_sft_combined_split_v0"

Standard library only. The window itself was not run in the container (no display, no GPU).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import queue
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DEFAULT_CONFIG = HERE / "combined_split_train.config.json"
DISTILL_SCRIPT = HERE / "distill_train.py"
SFT_VERSION = "0.1"  # same record format as merge_batches.py and caso_training.distill.format
RUN_MARKER = "SYNTHETIC"
TRAIN_FIELDS = (
    "base_model", "base_revision", "learning_rate", "epochs", "batch_size",
    "max_seq_len", "seed", "dataset", "val_fraction",
)


class ScreenError(Exception):
    """A problem that stops the screen from starting a run; the message says what to fix."""


# ---- config and inputs -------------------------------------------------------------------------

def load_screen_config(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    for key in ("train", "run", "teacher", "teacher_approval", "pair_version"):
        if key not in data:
            raise ScreenError(f"{path.name}: missing '{key}'")
    if set(data["train"]) != set(TRAIN_FIELDS):
        raise ScreenError(f"{path.name}: 'train' must have exactly the fields {', '.join(TRAIN_FIELDS)}")
    run = data["run"]
    if not isinstance(run.get("micro_batch"), int) or run["micro_batch"] < 1:
        raise ScreenError(f"{path.name}: run.micro_batch must be a positive integer")
    if run.get("optimizer") not in ("adamw", "adamw8bit"):
        raise ScreenError(f"{path.name}: run.optimizer must be adamw or adamw8bit")
    if not isinstance(run.get("grad_checkpointing"), bool):
        raise ScreenError(f"{path.name}: run.grad_checkpointing must be true or false")
    return data


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_pairs(path: Path) -> list[dict[str, Any]]:
    """Pair records of a split file. Every record must be accepted and carry a prompt and a target."""
    pairs: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fh:
        for lineno, raw in enumerate(fh, start=1):
            if not raw.strip():
                continue
            try:
                pair = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ScreenError(f"{path.name}:{lineno}: not valid JSON ({exc})") from exc
            if not pair.get("accepted") or not str(pair.get("target", "")).strip():
                raise ScreenError(f"{path.name}:{lineno}: not an accepted pair with a target")
            if not isinstance(pair.get("messages"), list):
                raise ScreenError(f"{path.name}:{lineno}: messages must be a list")
            pairs.append(pair)
    return pairs


def sft_record(pair: dict[str, Any]) -> dict[str, Any]:
    """Same record as merge_batches.sft_record: the prompt messages, then the teacher line last."""
    messages = [{"role": m["role"], "content": m["content"]} for m in pair["messages"]]
    messages.append({"role": "assistant", "content": str(pair["target"])})
    return {"sft_version": SFT_VERSION, "pair_id": pair["pair_id"], "messages": messages}


def count_cases(pairs: list[dict[str, Any]]) -> int:
    return len({p["case_id"] for p in pairs})


def check_split(
    train_path: Path, val_path: Path, stats: dict[str, Any]
) -> tuple[list[str], list[dict[str, Any]], list[dict[str, Any]]]:
    """Problems with the split files against split_stats.json, plus the parsed pairs.

    An empty error list means the files may be used. The pairs are returned so the run does not read them twice.
    """
    errors: list[str] = []
    for label, path, key in (("train", train_path, "train"), ("validation", val_path, "validation")):
        if not path.is_file():
            errors.append(f"{label} file not found: {path}")
        elif sha256_file(path) != stats[key]["sha256"]:
            errors.append(f"{label} file sha256 differs from split_stats.json")
    if errors:
        return errors, [], []
    train, val = read_pairs(train_path), read_pairs(val_path)
    if (len(train), count_cases(train)) != (stats["train"]["rows"], stats["train"]["cases"]):
        errors.append("train row or case count differs from split_stats.json")
    if (len(val), count_cases(val)) != (stats["validation"]["rows"], stats["validation"]["cases"]):
        errors.append("validation row or case count differs from split_stats.json")
    if {p["case_id"] for p in train} & {p["case_id"] for p in val}:
        errors.append("a case is on both sides of the split")
    return errors, train, val


def run_folder_problem(out_dir: Path) -> str | None:
    """None if out_dir is a usable NEW run folder, otherwise the reason it is not."""
    if RUN_MARKER not in out_dir.name:
        return f"the run folder name must contain {RUN_MARKER}"
    if out_dir.exists():
        if not out_dir.is_dir():
            return "the run folder path is a file"
        if any(out_dir.iterdir()):
            return "the run folder already has files: choose a new name"
    return None


# ---- run preparation ---------------------------------------------------------------------------

def build_manifest(
    screen: dict[str, Any],
    train_sft: Path,
    test_file: Path,
    train_records: list[dict[str, Any]],
    test_records: list[dict[str, Any]],
    source_files: dict[str, Any],
) -> dict[str, Any]:
    """Manifest with the fields distill_train.check_inputs reads. Values come from the files, not typed."""
    versions = sorted({str(p.get("pair_version")) for p in train_records + test_records})
    return {
        "options": {
            "accepted_only": True,
            "test_fraction": screen["train"]["val_fraction"],
            "split": "by case_id, seed %s (split_by_case_seed20261203/split_stats.json)" % screen["train"]["seed"],
        },
        "written_pair_versions": versions,
        "written_teachers": [screen["teacher"]],
        "teacher_approval": screen["teacher_approval"],
        "sources": [dict(source_files, partial_tail_skipped=False)],
        "sft": {"file": train_sft.name, "sha256": sha256_file(train_sft), "records": len(train_records)},
        "test": {"file": test_file.name, "sha256": sha256_file(test_file), "records": len(test_records)},
    }


def prepare_run(
    out_dir: Path,
    screen: dict[str, Any],
    train_path: Path,
    val_path: Path,
    train_pairs: list[dict[str, Any]],
    val_pairs: list[dict[str, Any]],
    log: Any,
) -> dict[str, Path]:
    """Write the chat-format files, the training config and the manifest into the new run folder."""
    data_dir = out_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    train_sft = data_dir / "train_sft.jsonl"
    test_file = data_dir / "validation_chat.jsonl"
    train_records = [sft_record(p) for p in train_pairs]
    test_records = [sft_record(p) for p in val_pairs]
    for path, records in ((train_sft, train_records), (test_file, test_records)):
        with path.open("w", encoding="utf-8", newline="\n") as fh:
            for record in records:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    config_path = out_dir / "train_config.json"
    config_path.write_text(json.dumps(screen["train"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest = build_manifest(
        screen, train_sft, test_file, train_pairs, val_pairs,
        {"file": train_path.name, "sha256": sha256_file(train_path), "records": len(train_pairs),
         "validation_file": val_path.name, "validation_sha256": sha256_file(val_path)},
    )
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    log(f"Arquivos de treino gravados em {data_dir} ({len(train_records)} treino, {len(test_records)} validação).")
    return {"sft": train_sft, "test": test_file, "manifest": manifest_path, "config": config_path}


def distill_command(python: str, out_dir: Path, paths: dict[str, Path], screen: dict[str, Any], approval_ref: str) -> list[str]:
    run = screen["run"]
    args = [
        python, str(DISTILL_SCRIPT),
        "--config", str(paths["config"]),
        "--sft", str(paths["sft"]),
        "--manifest", str(paths["manifest"]),
        "--test", str(paths["test"]),
        "--out-dir", str(out_dir),
        "--execute", "--approval-ref", approval_ref,
        "--micro-batch", str(run["micro_batch"]),
        "--optimizer", run["optimizer"],
    ]
    if run["grad_checkpointing"]:
        args.append("--grad-checkpointing")
    return args


def run_process(args: list[str], cwd: Path, log: Any) -> int:
    proc = subprocess.Popen(args, cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    assert proc.stdout is not None
    for line in proc.stdout:
        log(line.rstrip())
    return proc.wait()


# ---- progress (read from the run folder that distill_train.py writes) ---------------------------

def read_progress(out_dir: Path) -> dict[str, Any]:
    """Latest step, epoch, loss and test loss, and the planned number of steps, from the run folder."""
    info: dict[str, Any] = {"step": None, "planned": None, "epoch": None, "loss": None, "test_loss": None, "run_elapsed_s": None}
    plan = out_dir / "plan.json"
    if plan.is_file():
        try:
            info["planned"] = json.loads(plan.read_text(encoding="utf-8")).get("counts", {}).get("steps_planned")
        except (ValueError, OSError):
            pass
    events = out_dir / "progress.jsonl"
    if not events.is_file():
        return info
    for raw in events.read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(raw)
        except ValueError:
            continue  # a partly written last line
        if event.get("type") == "train":
            info.update(step=event.get("step"), epoch=event.get("epoch"), loss=event.get("loss"),
                        run_elapsed_s=event.get("elapsed_s"))
        elif event.get("type") == "eval" and event.get("test_loss") is not None:
            info["test_loss"] = event["test_loss"]
    return info


def format_elapsed(seconds: float) -> str:
    seconds = int(seconds)
    return f"{seconds // 3600:02d}:{(seconds % 3600) // 60:02d}:{seconds % 60:02d}"


def progress_fraction(info: dict[str, Any]) -> float:
    if not info.get("step") or not info.get("planned"):
        return 0.0
    return min(1.0, info["step"] / info["planned"])


# ---- window ------------------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    parser.add_argument("--train", required=True, help="train split file (raw pairs, from the by-case split)")
    parser.add_argument("--validation", required=True, help="validation split file (raw pairs)")
    parser.add_argument("--split-stats", required=True, help="split_stats.json beside the split files")
    parser.add_argument("--out-dir", required=True, help="NEW run folder; its name must contain SYNTHETIC")
    parser.add_argument("--python", default=sys.executable, help="Python with torch and transformers (GPU PC)")
    args = parser.parse_args(argv)

    import tkinter as tk
    from tkinter import messagebox, ttk

    screen = load_screen_config(Path(args.config))
    train_path, val_path = Path(args.train), Path(args.validation)
    stats_path, out_dir = Path(args.split_stats), Path(args.out_dir)
    stats = json.loads(stats_path.read_text(encoding="utf-8"))
    train_cfg = screen["train"]

    root = tk.Tk()
    root.title("Caso Aberto: treino da destilação (Fase 5), split por caso")
    root.geometry("980x760")
    frame = ttk.Frame(root, padding=12)
    frame.pack(fill="both", expand=True)
    frame.columnconfigure(1, weight=1)

    messages: queue.Queue[tuple[str, Any]] = queue.Queue()
    state: dict[str, Any] = {"running": False, "started_at": None, "check_errors": None, "train_pairs": None, "val_pairs": None}

    def log_put(text: str) -> None:
        messages.put(("log", text))

    rows = [
        ("Arquivo de entrada (treino)", str(train_path)),
        ("sha256 esperado (split_stats.json)", stats["train"]["sha256"]),
        ("Validação (arquivo)", str(val_path)),
        ("sha256 esperado da validação", stats["validation"]["sha256"]),
        ("Treino", f"{stats['train']['rows']} pares, {stats['train']['cases']} casos"),
        ("Validação", f"{stats['validation']['rows']} pares, {stats['validation']['cases']} casos (split por caso, seed {train_cfg['seed']})"),
        ("Pasta de saída (nova)", str(out_dir)),
        ("Modelo base", f"{train_cfg['base_model']} @ {train_cfg['base_revision']}"),
        ("Hiperparâmetros", f"taxa {train_cfg['learning_rate']}, épocas {train_cfg['epochs']}, lote {train_cfg['batch_size']} "
                            f"(micro-lote {screen['run']['micro_batch']}), max_seq_len {train_cfg['max_seq_len']}, "
                            f"otimizador {screen['run']['optimizer']}, checkpoint de gradiente "
                            f"{'sim' if screen['run']['grad_checkpointing'] else 'não'}, semente {train_cfg['seed']}"),
        ("Teacher e aprovação", f"{screen['teacher']}; {screen['teacher_approval']}"),
    ]
    for i, (label, value) in enumerate(rows):
        ttk.Label(frame, text=label, font=("Segoe UI", 9)).grid(row=i, column=0, sticky="nw", pady=2, padx=(0, 10))
        ttk.Label(frame, text=value, font=("Segoe UI", 10), wraplength=700, justify="left").grid(row=i, column=1, sticky="w", pady=2)
    base = len(rows)

    status = tk.StringVar(value="Conferindo os arquivos (só leitura)...")
    timer = tk.StringVar(value="Tempo decorrido: 00:00:00")
    progress_text = tk.StringVar(value="Passo: - (aguardando início)")
    ttk.Label(frame, textvariable=status, font=("Segoe UI", 14, "bold")).grid(row=base, column=0, columnspan=2, sticky="w", pady=(12, 2))
    ttk.Label(frame, textvariable=timer, font=("Segoe UI", 11)).grid(row=base + 1, column=0, columnspan=2, sticky="w")
    ttk.Label(frame, textvariable=progress_text, font=("Segoe UI", 11)).grid(row=base + 2, column=0, columnspan=2, sticky="w")
    bar = ttk.Progressbar(frame, maximum=1.0, length=600)
    bar.grid(row=base + 3, column=0, columnspan=2, sticky="ew", pady=4)

    log_box = tk.Text(frame, height=12, wrap="none", font=("Consolas", 9), state="disabled")
    log_box.grid(row=base + 4, column=0, columnspan=2, sticky="nsew", pady=8)
    frame.rowconfigure(base + 4, weight=1)

    buttons = ttk.Frame(frame)
    buttons.grid(row=base + 5, column=0, columnspan=2, sticky="w")
    start_button = ttk.Button(buttons, text="Iniciar treino", state="disabled", command=lambda: start())
    start_button.pack(side="left")
    ttk.Button(buttons, text="Atualizar", command=lambda: refresh()).pack(side="left", padx=8)

    def append_log(text: str) -> None:
        log_box.config(state="normal")
        log_box.insert("end", text + "\n")
        log_box.see("end")
        log_box.config(state="disabled")

    def refresh() -> None:
        if state["running"]:
            return
        problem = run_folder_problem(out_dir)
        if problem:
            status.set(f"Pasta de saída: {problem}")
            start_button.config(state="disabled")
            return
        if state["check_errors"] is None:
            status.set("Conferindo os arquivos (só leitura)...")
            start_button.config(state="disabled")
            return
        if state["check_errors"]:
            status.set("Os arquivos não conferem com split_stats.json: não iniciar")
            start_button.config(state="disabled")
            return
        status.set("Pronto. Nada foi iniciado: só o botão inicia o treino.")
        start_button.config(state="normal")

    def check_files() -> None:
        def work() -> None:
            errors, train, val = check_split(train_path, val_path, stats)
            messages.put(("checked", (errors, train, val)))
        threading.Thread(target=work, daemon=True).start()

    def start() -> None:
        if state["running"]:
            return
        problem = run_folder_problem(out_dir)
        if problem:
            messagebox.showerror("Iniciar treino", problem)
            return
        if not messagebox.askyesno(
            "Iniciar treino",
            f"Iniciar o treino da destilação com {stats['train']['rows']} pares de treino e "
            f"{stats['validation']['rows']} de validação, modelo {train_cfg['base_model']}, "
            f"na pasta nova {out_dir.name}? Leva horas e usa a GPU.",
        ):
            return
        state.update(running=True, started_at=time.time())
        start_button.config(state="disabled")
        status.set("Preparando a pasta de saída...")
        approval = f"Start button, split_train_screen, {dt.datetime.now().isoformat(timespec='seconds')}"

        def work() -> None:
            try:
                out_dir.mkdir(parents=True, exist_ok=False)
                paths = prepare_run(out_dir, screen, train_path, val_path,
                                    state["train_pairs"], state["val_pairs"], log_put)
                cmd = distill_command(args.python, out_dir, paths, screen, approval)
                log_put("Iniciando: " + " ".join(cmd))
                code = run_process(cmd, DISTILL_SCRIPT.parent, log_put)
                messages.put(("finished", code))
            except Exception as exc:  # shown in the window, nothing is hidden
                messages.put(("error", str(exc)))
        threading.Thread(target=work, daemon=True).start()

    def drain() -> None:
        while True:
            try:
                kind, payload = messages.get_nowait()
            except queue.Empty:
                break
            if kind == "log":
                append_log(payload)
            elif kind == "checked":
                errors, train, val = payload
                state["check_errors"] = errors
                state["train_pairs"], state["val_pairs"] = train, val
                for err in errors:
                    append_log("Conferência: " + err)
                refresh()
            elif kind == "finished":
                state["running"] = False
                status.set("Treino terminou" if payload == 0 else f"Treino parou com código {payload}")
                refresh()
            elif kind == "error":
                state["running"] = False
                append_log("Erro: " + payload)
                status.set("Erro antes ou durante o treino: veja o registro")
        root.after(150, drain)

    def tick() -> None:
        if state["started_at"] is not None:
            timer.set(f"Tempo decorrido: {format_elapsed(time.time() - state['started_at'])}")
            info = read_progress(out_dir)
            if info["step"] is not None:
                planned = info["planned"] or "?"
                text = f"Passo {info['step']} de {planned}, época {info['epoch']}"
                if isinstance(info["loss"], (int, float)):
                    text += f", perda de treino {info['loss']:.4f}"
                if isinstance(info["test_loss"], (int, float)):
                    text += f", perda de validação {info['test_loss']:.4f}"
                progress_text.set(text)
                bar.config(value=progress_fraction(info))
        root.after(2000, tick)

    check_files()
    refresh()
    drain()
    tick()
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
