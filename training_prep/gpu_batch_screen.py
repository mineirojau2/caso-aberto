#!/usr/bin/env python3
"""Windows screen for one GPU pair batch (Fase 5), on tkinter from the standard Python.

Shows every setting of the batch (teacher, pair version, start seed, batch size, input and
output folders), the status, and the accepted and rejected counts. The batch starts only with
the button, after a confirmation, and only into an output folder that is empty (or does not
exist yet). Nothing starts by itself.

What the batch runs: the generator's own command, `python -m caso_training.data_gen.progress_app
--teacher gguf-q6k --batch-size N --start-seed S --no-gui`, from the `training/` folder. That
generator writes into its own `training/data_gen/runs/` folder, so when the run ends this screen
copies the new batch files into the output folder and checks each copy by SHA-256.

Usage (PowerShell, from training_prep/):
    python gpu_batch_screen.py --training-dir "C:\\...\\training" --out-dir "C:\\...\\lote_gpu_01"

Standard library only. The GUI itself was not run in the container: the helpers are tested.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DEFAULT_CONFIG = HERE / "gpu_batch.config.json"
GENERATOR_MODULE = "caso_training.data_gen.progress_app"
TEACHER_FLAG = "gguf-q6k"


def load_config(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    for key in ("teacher", "teacher_commit", "pair_version", "batch_size", "start_seed"):
        if key not in data:
            raise ValueError(f"{path}: missing '{key}'")
    if not isinstance(data["batch_size"], int) or data["batch_size"] <= 0:
        raise ValueError(f"{path}: batch_size must be a positive integer")
    if not isinstance(data["start_seed"], int) or data["start_seed"] < 0:
        raise ValueError(f"{path}: start_seed must be a non-negative integer")
    return data


def folder_state(folder: Path) -> str:
    """'missing', 'empty' or 'not_empty'. Only an empty or missing folder may receive a batch."""
    if not folder.exists():
        return "missing"
    if not folder.is_dir():
        return "not_empty"
    return "empty" if not any(folder.iterdir()) else "not_empty"


def build_command(python: str, training_dir: Path, config: dict[str, Any], start_seed: int) -> tuple[list[str], Path]:
    args = [
        python, "-m", GENERATOR_MODULE,
        "--teacher", TEACHER_FLAG,
        "--batch-size", str(config["batch_size"]),
        "--start-seed", str(start_seed),
        "--no-gui",
    ]
    return args, training_dir


def batch_files(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.glob("batch_*.jsonl"))


def count_pairs(path: Path) -> tuple[int, int, int]:
    """(lines, accepted, rejected). A partial last line that does not parse is not counted."""
    lines = accepted = rejected = 0
    with path.open("r", encoding="utf-8") as fh:
        for raw in fh:
            try:
                pair = json.loads(raw)
            except json.JSONDecodeError:
                continue
            lines += 1
            if pair.get("accepted"):
                accepted += 1
            else:
                rejected += 1
    return lines, accepted, rejected


def folder_summary(folder: Path) -> dict[str, int]:
    total = acc = rej = 0
    for path in batch_files(folder):
        lines, a, r = count_pairs(path)
        total += lines
        acc += a
        rej += r
    return {"files": len(batch_files(folder)), "pairs": total, "accepted": acc, "rejected": rej}


def next_seed_from_stats(folder: Path) -> int | None:
    """The next seed after the last finished batch in `folder`, if a .stats.json says so."""
    seeds = []
    for path in folder.glob("*.stats.json") if folder.is_dir() else []:
        try:
            seeds.append(int(json.loads(path.read_text(encoding="utf-8"))["next_seed"]))
        except (KeyError, ValueError, json.JSONDecodeError, OSError):
            continue
    return max(seeds) if seeds else None


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def copy_verified(sources: list[Path], out_dir: Path) -> list[str]:
    """Copy each source into out_dir and compare SHA-256. Raises if a copy does not match."""
    out_dir.mkdir(parents=True, exist_ok=True)
    copied = []
    for src in sources:
        dst = out_dir / src.name
        shutil.copyfile(src, dst)
        if sha256_file(src) != sha256_file(dst):
            raise OSError(f"copy of {src.name} does not match its SHA-256")
        copied.append(dst.name)
    return copied


def new_outputs(runs_dir: Path, before: set[str]) -> list[Path]:
    """Batch and stats files that appeared in the generator's runs folder during this run."""
    if not runs_dir.is_dir():
        return []
    return sorted(
        p for p in runs_dir.iterdir()
        if p.name not in before and p.name.startswith("batch_") and (p.suffix == ".jsonl" or p.name.endswith(".stats.json"))
    )


def new_batch_file(runs_dir: Path, before: set[str]) -> Path | None:
    """The first batch .jsonl that appeared in the runs folder since `before` (the file being written now)."""
    if not runs_dir.is_dir():
        return None
    for p in sorted(runs_dir.glob("batch_*.jsonl")):
        if p.name not in before:
            return p
    return None


def start_generator(args: list[str], cwd: Path) -> subprocess.Popen:
    return subprocess.Popen(args, cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace")


def pump_output(proc: subprocess.Popen, log: Any) -> None:
    assert proc.stdout is not None
    for line in proc.stdout:
        log(line.rstrip())


def format_counts(summary: dict[str, int]) -> str:
    return (f"Aceitos: {summary['accepted']}   Rejeitados: {summary['rejected']}   "
            f"Pares: {summary['pairs']}   Arquivos: {summary['files']}")


def open_folder(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        os.startfile(str(folder))  # type: ignore[attr-defined]  # Windows only
    else:
        subprocess.Popen(["xdg-open", str(folder)])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    parser.add_argument("--training-dir", required=True, help="the training/ folder of the repository")
    parser.add_argument("--out-dir", required=True, help="empty folder that will receive the batch")
    parser.add_argument("--python", default=sys.executable)
    args = parser.parse_args(argv)

    import tkinter as tk
    from tkinter import messagebox, ttk

    config = load_config(Path(args.config))
    training_dir = Path(args.training_dir)
    out_dir = Path(args.out_dir)
    runs_dir = training_dir / "data_gen" / "runs"

    root = tk.Tk()
    root.title("Caso Aberto: lote de pares na GPU (Fase 5)")
    root.geometry("900x620")
    fields = {}
    frame = ttk.Frame(root, padding=12)
    frame.pack(fill="both", expand=True)

    start_seed = tk.IntVar(value=next_seed_from_stats(out_dir) or config["start_seed"])
    rows = [
        ("Teacher", config["teacher"]),
        ("Commit do teacher", config["teacher_commit"]),
        ("Versão dos pares", config["pair_version"]),
        ("Tamanho do lote", str(config["batch_size"])),
        ("Pasta de entrada (training)", str(training_dir)),
        ("Pasta de saída", str(out_dir)),
    ]
    for i, (label, value) in enumerate(rows):
        ttk.Label(frame, text=label, font=("Segoe UI", 9)).grid(row=i, column=0, sticky="w", pady=2)
        ttk.Label(frame, text=value, font=("Segoe UI", 10, "bold")).grid(row=i, column=1, sticky="w", pady=2)
    ttk.Label(frame, text="Seed inicial", font=("Segoe UI", 9)).grid(row=len(rows), column=0, sticky="w", pady=2)
    ttk.Entry(frame, textvariable=start_seed, width=12).grid(row=len(rows), column=1, sticky="w", pady=2)

    status = tk.StringVar(value="")
    counts = tk.StringVar(value="")
    fields["status"] = ttk.Label(frame, textvariable=status, font=("Segoe UI", 14, "bold"))
    fields["status"].grid(row=8, column=0, columnspan=2, sticky="w", pady=(12, 2))
    ttk.Label(frame, textvariable=counts, font=("Segoe UI", 11)).grid(row=9, column=0, columnspan=2, sticky="w")

    log_box = tk.Text(frame, height=14, wrap="none", font=("Consolas", 9), state="disabled")
    log_box.grid(row=10, column=0, columnspan=2, sticky="nsew", pady=10)
    frame.rowconfigure(10, weight=1)
    frame.columnconfigure(1, weight=1)

    # Worker thread -> Tk thread. Items: a log line (str), ("live", summary) or "__refresh__".
    messages: queue.Queue[Any] = queue.Queue()

    def write_log(text: str) -> None:
        messages.put(text)

    def drain() -> None:
        while True:
            try:
                item = messages.get_nowait()
            except queue.Empty:
                break
            if item == "__refresh__":
                refresh()
            elif isinstance(item, tuple) and item[0] == "live":
                counts.set(format_counts(item[1]))
            else:
                log_box.config(state="normal")
                log_box.insert("end", item + "\n")
                log_box.see("end")
                log_box.config(state="disabled")
        root.after(150, drain)

    def refresh() -> None:
        state = folder_state(out_dir)
        summary = folder_summary(out_dir)
        if state == "not_empty":
            status.set("Pasta de saída não está vazia: escolha outra")
        elif summary["files"]:
            status.set("Lote concluído")
        else:
            status.set("Pronto para iniciar")
        counts.set(format_counts(summary))

    def start() -> None:
        if folder_state(out_dir) == "not_empty":
            messagebox.showerror("Iniciar lote", "A pasta de saída não está vazia. Escolha uma pasta vazia.")
            return
        seed = start_seed.get()
        if not messagebox.askyesno(
            "Iniciar lote",
            f"Iniciar o lote de {config['batch_size']} pares na GPU, a partir da seed {seed}, "
            f"com o teacher {config['teacher']}? Leva horas.",
        ):
            return
        start_button.config(state="disabled")
        status.set("Gerando na GPU...")
        command, cwd = build_command(args.python, training_dir, config, seed)
        before = {p.name for p in runs_dir.iterdir()} if runs_dir.is_dir() else set()

        def work() -> None:
            proc = start_generator(command, cwd)
            reader = threading.Thread(target=pump_output, args=(proc, write_log), daemon=True)
            reader.start()
            live_file: Path | None = None
            while proc.poll() is None:
                # Live counts: the generator writes each pair to its batch file as it finishes.
                live_file = live_file or new_batch_file(runs_dir, before)
                if live_file is not None:
                    lines, acc, rej = count_pairs(live_file)
                    messages.put(("live", {"files": 1, "pairs": lines, "accepted": acc, "rejected": rej}))
                time.sleep(2)
            reader.join()
            code = proc.returncode
            if code != 0:
                write_log(f"O gerador terminou com código {code}. Nada foi copiado.")
            else:
                copied = copy_verified(new_outputs(runs_dir, before), out_dir)
                write_log(f"Copiados e conferidos por SHA-256: {', '.join(copied) or 'nenhum arquivo novo'}")
            messages.put("__refresh__")

        threading.Thread(target=work, daemon=True).start()

    buttons = ttk.Frame(frame)
    buttons.grid(row=11, column=0, columnspan=2, sticky="w")
    start_button = ttk.Button(buttons, text="Iniciar lote", command=start)
    start_button.pack(side="left")
    ttk.Button(buttons, text="Atualizar", command=refresh).pack(side="left", padx=8)
    ttk.Button(buttons, text="Abrir pasta de saída", command=lambda: open_folder(out_dir)).pack(side="left")
    refresh()
    drain()
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
