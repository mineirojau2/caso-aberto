"""Windows progress window for pair generation (Phase 5), on tkinter from the standard Python.

Shows the batch as ``done/target``, every line the teacher wrote (kept and discarded, with the
reason), the elapsed time, the estimated time left, and a pause/continue button. When a batch
ends, "Iniciar mais 1000" starts the next batch right after the last seed used.

Usage (from training/, inside the project venv):
    python -m caso_training.data_gen.progress_app
    python -m caso_training.data_gen.progress_app --teacher fixture --batch-size 5 --no-gui

The default teacher is the approved Qwen2.5-7B-Instruct on CPU, which is slow: expect minutes
per line on a desktop CPU. ``--teacher gpu`` runs the same model as the pinned Q4_K_M GGUF on the
GPU (llama.cpp, all layers offloaded; model folder training/models/qwen2.5-7b-instruct-gguf).
``--teacher fixture`` is the pipeline test teacher (not a model).
Output goes to training/data_gen/runs/ and is git-ignored. Files from the fixture are marked
SAMPLE in their stats; files from the CPU teacher are marked CPU_RUN and from the GPU teacher GPU_RUN.
"""

from __future__ import annotations

import argparse
import json
import queue
import random
import threading
import time
import traceback
from datetime import datetime
from pathlib import Path
from typing import Any

from caso_training.data_gen.batch import BATCH_SIZE, BatchResult, generate_batch
from caso_training.data_gen.pairs import Pair
from caso_training.data_gen.pipeline import EchoFixture

RUNS_DIR = Path(__file__).resolve().parents[2] / "data_gen" / "runs"
FIXTURE_LABEL = "fixture (teste do pipeline, não é modelo)"
QWEN_LABEL = "qwen2.5-7b-instruct (CPU, lento)"
GPU_LABEL = "qwen2.5-7b-instruct (GPU, GGUF Q4_K_M)"
GPU_MODEL_DIR = Path(__file__).resolve().parents[2] / "models" / "qwen2.5-7b-instruct-gguf"
RNG_SEED = 5


def build_teacher(label: str) -> Any:
    if label == FIXTURE_LABEL:
        return EchoFixture()
    if label == GPU_LABEL:
        from caso_training.data_gen.teacher import GgufTeacher

        return GgufTeacher(GPU_MODEL_DIR, n_gpu_layers=-1, n_threads=4)
    from caso_training.data_gen.teacher import QwenTeacher

    return QwenTeacher(device="cpu")


def _fmt_seconds(value: float | None) -> str:
    if value is None:
        return "--:--:--"
    value = int(max(0, value))
    return f"{value // 3600:02d}:{value % 3600 // 60:02d}:{value % 60:02d}"


class Session:
    """State that survives from one batch to the next."""

    def __init__(self, label: str) -> None:
        self.label = label
        self.teacher: Any = None
        self.rng = random.Random(RNG_SEED)
        self.next_seed = 0
        self.batch_no = 0


def _marker(label: str) -> str:
    if label == FIXTURE_LABEL:
        return "SAMPLE"
    return "GPU_RUN" if label == GPU_LABEL else "CPU_RUN"


def output_path(batch_no: int, start_seed: int) -> Path:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return RUNS_DIR / f"batch_{batch_no:03d}_seeds{start_seed:05d}_{stamp}.jsonl"


def run_batch_into(
    session: Session,
    target: int,
    out: Path,
    on_pair: Any,
    wait: Any,
) -> BatchResult:
    """Run one batch and write each pair to ``out`` as it is finished. Shared by GUI and CLI."""
    if session.teacher is None:
        session.teacher = build_teacher(session.label)
    marker = _marker(session.label)
    out.parent.mkdir(parents=True, exist_ok=True)
    start = session.next_seed
    with out.open("a", encoding="utf-8") as fh:

        def write_and_report(pair: Pair) -> None:
            fh.write(json.dumps(pair.to_json(), ensure_ascii=False) + "\n")
            fh.flush()
            on_pair(pair)

        result = generate_batch(
            session.teacher, start, target, session.rng, write_and_report, wait
        )
    stats = result.to_stats(session.teacher.name, marker)
    out.with_suffix(".stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    session.next_seed = result.next_seed
    session.batch_no += 1
    return result


def _label_for(teacher: str) -> str:
    return {"fixture": FIXTURE_LABEL, "gpu": GPU_LABEL}.get(teacher, QWEN_LABEL)


def run_cli(args: argparse.Namespace) -> int:
    session = Session(_label_for(args.teacher))
    session.next_seed = args.start_seed
    out = output_path(1, args.start_seed)
    started = time.perf_counter()

    def show(pair: Pair) -> None:
        verdict = "OK " if pair.accepted else "NAO"
        text = pair.target if pair.accepted else (pair.attempt_log[-1]["line"] if pair.attempt_log else "")
        print(f"[{verdict}] {pair.pair_id} {pair.speaker}: {text}", flush=True)
        if not pair.accepted:
            for attempt in pair.attempt_log:
                print(f"      tentativa {attempt['attempt']}: {attempt['issues']}", flush=True)

    result = run_batch_into(session, args.batch_size, out, show, None)
    elapsed = time.perf_counter() - started
    print(f"lote concluido: {result.accepted}/{result.done} aceitos em {_fmt_seconds(elapsed)}")
    print(f"arquivo: {out}")
    return 0


class ProgressApp:
    POLL_MS = 150

    def __init__(self, root: Any, label: str, batch_size: int) -> None:
        import tkinter as tk
        from tkinter import ttk

        self.tk = tk
        self.ttk = ttk
        self.root = root
        self.batch_size = batch_size
        self.session = Session(label)
        self.events: queue.Queue[tuple[str, Any]] = queue.Queue()
        self.resume = threading.Event()
        self.resume.set()
        self.stop = threading.Event()
        self.worker: threading.Thread | None = None
        self.running = False
        self.paused = False
        self.active_base = 0.0
        self.running_since: float | None = None
        self.done = 0
        self.target = batch_size
        self.accepted = 0
        self.discarded = 0
        self.out: Path | None = None

        root.title("Caso Aberto: geração de pares na CPU")
        root.geometry("1000x700")
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self._build(label)
        self.root.after(self.POLL_MS, self.poll)
        self.root.after(1000, self.tick)

    def _build(self, label: str) -> None:
        tk, ttk = self.tk, self.ttk
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill="x")
        ttk.Label(top, text="Teacher:").pack(side="left")
        self.teacher_var = tk.StringVar(value=label)
        self.teacher_box = ttk.Combobox(
            top, textvariable=self.teacher_var, width=42, state="readonly",
            values=[FIXTURE_LABEL, QWEN_LABEL, GPU_LABEL],
        )
        self.teacher_box.pack(side="left", padx=6)

        self.batch_label = ttk.Label(self.root, text="Lote 1: ainda não iniciado", font=("Segoe UI", 12, "bold"))
        self.batch_label.pack(fill="x", padx=10)
        self.progress_text = tk.StringVar(value=f"0/{self.batch_size}")
        self.bar = ttk.Progressbar(self.root, maximum=self.batch_size, value=0)
        self.bar.pack(fill="x", padx=10, pady=6)
        ttk.Label(self.root, textvariable=self.progress_text, font=("Segoe UI", 16, "bold")).pack(padx=10, anchor="w")

        stats = ttk.Frame(self.root, padding=(10, 4))
        stats.pack(fill="x")
        self.stat_vars = {name: tk.StringVar(value="-") for name in ("accepted", "discarded", "elapsed", "eta", "state")}
        for col, (name, title) in enumerate(
            [("accepted", "Aceitas"), ("discarded", "Descartadas"), ("elapsed", "Tempo decorrido"),
             ("eta", "Tempo estimado restante"), ("state", "Estado")]
        ):
            ttk.Label(stats, text=title).grid(row=0, column=col, sticky="w", padx=8)
            ttk.Label(stats, textvariable=self.stat_vars[name], font=("Segoe UI", 11, "bold")).grid(
                row=1, column=col, sticky="w", padx=8
            )

        buttons = ttk.Frame(self.root, padding=10)
        buttons.pack(fill="x")
        self.pause_btn = ttk.Button(buttons, text="Pausar", command=self.toggle_pause, state="disabled")
        self.pause_btn.pack(side="left")
        self.start_btn = ttk.Button(buttons, text=f"Iniciar lote de {self.batch_size}", command=self.start_batch)
        self.start_btn.pack(side="left", padx=8)
        self.open_btn = ttk.Button(buttons, text="Abrir pasta de saída", command=self.open_folder)
        self.open_btn.pack(side="left")

        panes = ttk.Frame(self.root, padding=(10, 0))
        panes.pack(fill="both", expand=True)
        panes.columnconfigure(0, weight=1)
        panes.columnconfigure(1, weight=1)
        panes.rowconfigure(1, weight=1)
        ttk.Label(panes, text="Falas geradas (aceitas)", font=("Segoe UI", 11, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(panes, text="Falas descartadas (e o motivo)", font=("Segoe UI", 11, "bold")).grid(row=0, column=1, sticky="w")
        self.kept_box = self._text(panes, 1, 0, "#e8f5e9")
        self.dropped_box = self._text(panes, 1, 1, "#fdecea")

        self.status = ttk.Label(self.root, text="Pronto. Escolha o teacher e clique em Iniciar.", padding=6)
        self.status.pack(fill="x")

    def _text(self, parent: Any, row: int, col: int, bg: str) -> Any:
        tk, ttk = self.tk, self.ttk
        frame = ttk.Frame(parent)
        frame.grid(row=row, column=col, sticky="nsew", padx=4)
        scroll = ttk.Scrollbar(frame)
        scroll.pack(side="right", fill="y")
        box = tk.Text(frame, wrap="word", height=12, bg=bg, state="disabled", yscrollcommand=scroll.set,
                      font=("Segoe UI", 10))
        box.pack(side="left", fill="both", expand=True)
        scroll.config(command=box.yview)
        return box

    def _append(self, box: Any, line: str) -> None:
        box.configure(state="normal")
        box.insert("end", line + "\n")
        box.see("end")
        box.configure(state="disabled")

    # --- controls -------------------------------------------------------

    def start_batch(self) -> None:
        if self.running:
            return
        self.session.label = self.teacher_var.get()
        self.teacher_box.configure(state="disabled")
        self.target = self.batch_size
        self.done = self.accepted = self.discarded = 0
        self.active_base = 0.0
        self.running_since = time.monotonic()
        self.running = True
        self.paused = False
        self.resume.set()
        self.stop.clear()
        self.out = output_path(self.session.batch_no + 1, self.session.next_seed)
        start = self.session.next_seed
        self.batch_label.configure(
            text=f"Lote {self.session.batch_no + 1}: seeds a partir de {start}, arquivo {self.out.name}"
        )
        self.bar.configure(maximum=self.target, value=0)
        self.progress_text.set(f"0/{self.target}")
        self.start_btn.configure(state="disabled")
        self.pause_btn.configure(state="normal", text="Pausar")
        self._append(self.kept_box, f"--- lote {self.session.batch_no + 1} (seeds a partir de {start}) ---")
        self._append(self.dropped_box, f"--- lote {self.session.batch_no + 1} ---")
        self.status.configure(text="Carregando o teacher e gerando...")
        self.stat_vars["state"].set("gerando")
        self.worker = threading.Thread(target=self._work, args=(self.out,), daemon=True)
        self.worker.start()

    def toggle_pause(self) -> None:
        if not self.running:
            return
        if self.paused:
            self.paused = False
            self.running_since = time.monotonic()
            self.resume.set()
            self.pause_btn.configure(text="Pausar")
            self.stat_vars["state"].set("gerando")
        else:
            self.paused = True
            if self.running_since is not None:
                self.active_base += time.monotonic() - self.running_since
            self.running_since = None
            self.resume.clear()
            self.pause_btn.configure(text="Continuar")
            self.stat_vars["state"].set("pausado")

    def open_folder(self) -> None:
        RUNS_DIR.mkdir(parents=True, exist_ok=True)
        import os

        if hasattr(os, "startfile"):
            os.startfile(RUNS_DIR)  # Windows only
        else:
            self.status.configure(text=str(RUNS_DIR))

    def on_close(self) -> None:
        self.stop.set()
        self.resume.set()
        self.root.destroy()

    # --- worker thread --------------------------------------------------

    def _work(self, out: Path) -> None:
        def wait() -> bool:
            while not self.resume.is_set() and not self.stop.is_set():
                self.resume.wait(0.2)
            return not self.stop.is_set()

        try:
            if self.session.teacher is None:
                self.events.put(("loading", self.session.label))
            result = run_batch_into(
                self.session, self.target, out,
                on_pair=lambda pair: self.events.put(("pair", pair)),
                wait=wait,
            )
            self.events.put(("done", result))
        except Exception:  # shown in the window, not swallowed
            self.events.put(("error", traceback.format_exc()))

    # --- UI loop --------------------------------------------------------

    def poll(self) -> None:
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "loading":
                    self.status.configure(text=f"Carregando {payload}. Isso pode demorar.")
                elif kind == "pair":
                    self._on_pair(payload)
                elif kind == "done":
                    self._on_done(payload)
                elif kind == "error":
                    self._on_error(payload)
        except queue.Empty:
            pass
        self.root.after(self.POLL_MS, self.poll)

    def _elapsed(self) -> float:
        extra = time.monotonic() - self.running_since if self.running_since is not None else 0.0
        return self.active_base + extra

    def _on_pair(self, pair: Pair) -> None:
        self.done += 1
        self.accepted += int(pair.accepted)
        if pair.accepted:
            self._append(self.kept_box, f"[{pair.pair_id}] {pair.speaker}: {pair.target}")
        for attempt in pair.attempt_log:
            if attempt["accepted"]:
                continue
            self.discarded += 1
            last = attempt["attempt"] == pair.attempts and not pair.accepted
            label = "todas as tentativas falharam" if last else f"tentativa {attempt['attempt']}"
            self._append(
                self.dropped_box,
                f"[{pair.pair_id}] {pair.speaker} ({label}): {attempt['line']}\n"
                f"    motivo: {', '.join(attempt['issues']) or '-'}",
            )
        self.bar.configure(value=self.done)
        self.progress_text.set(f"{self.done}/{self.target}")
        self.stat_vars["accepted"].set(str(self.accepted))
        self.stat_vars["discarded"].set(str(self.discarded))
        self._refresh_times()

    def _refresh_times(self) -> None:
        elapsed = self._elapsed()
        self.stat_vars["elapsed"].set(_fmt_seconds(elapsed))
        if self.done and self.running:
            remaining = elapsed / self.done * (self.target - self.done)
            self.stat_vars["eta"].set(_fmt_seconds(remaining))
        elif not self.running:
            self.stat_vars["eta"].set("--:--:--" if self.done == 0 else "00:00:00")

    def tick(self) -> None:
        if self.running and not self.paused:
            self._refresh_times()
        self.root.after(1000, self.tick)

    def _on_done(self, result: BatchResult) -> None:
        self.running = False
        self.running_since = None
        self.session.next_seed = result.next_seed
        self.stat_vars["state"].set("parado" if result.stopped else "concluído")
        self.pause_btn.configure(state="disabled", text="Pausar")
        self.start_btn.configure(
            state="normal", text=f"Iniciar mais {self.batch_size}"
        )
        self.status.configure(
            text=f"Lote terminado: {result.accepted}/{result.done} aceitas. Arquivo: {self.out}"
        )

    def _on_error(self, text: str) -> None:
        self.running = False
        self.stat_vars["state"].set("erro")
        self.pause_btn.configure(state="disabled")
        self.start_btn.configure(state="normal")
        self.status.configure(text="Erro. Veja o texto na janela de terminal.")
        print(text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--teacher", default="qwen", choices=["fixture", "qwen", "gpu"])
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE)
    parser.add_argument("--start-seed", type=int, default=0)
    parser.add_argument("--no-gui", action="store_true", help="run one batch in the terminal")
    args = parser.parse_args(argv)
    if args.no_gui:
        return run_cli(args)
    import tkinter as tk

    label = _label_for(args.teacher)
    root = tk.Tk()
    ProgressApp(root, label, args.batch_size)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
