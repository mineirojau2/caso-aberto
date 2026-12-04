"""Windows screen for the automatic training run: generate a case, then train on it (SAMPLE).

Two steps, no typing of answers:
- "Gerar caso" builds a verified case from a seed (the Mundo's generator), shows every detail
  (culprit, crime, rooms, suspects, profiles, lore, planned lies), and saves the case document.
- "Treinar" builds free questions about that case (three kinds), makes a candidate answer for each,
  runs the same checks, and writes every turn to the output folder.

The run happens in a background thread (``worker.TrainingWorker``), so the window keeps responding
while the model loads and answers. The window reads the worker's messages on a timer.

Answers come from the templates unless "Respostas do modelo treinado" is ticked. Then the checkpoint
in the model folder is loaded, and the window shows the path of the model that answers.

Usage (from training/, on the PC):
    python -m caso_training.free_dialogue.auto_screen --minutes 30 --out-dir data\\free_turns
"""

from __future__ import annotations

import argparse
import queue
import sys
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, ttk

from caso_training.free_dialogue.auto import (
    AUTO_MARKER as MARKER,
)
from caso_training.free_dialogue.auto import (
    DEFAULT_MODEL_PATH,
    DEFAULT_PROBE_EVERY,
    DEFAULT_TURNS_PER_MINUTE,
)
from caso_training.free_dialogue.generated import (
    GeneratedCase,
    describe_case,
    generate_case,
    write_case,
)
from caso_training.free_dialogue.session import (
    DEFAULT_SESSION_MINUTES,
    SessionClock,
    SessionError,
    clock_text,
)
from caso_training.free_dialogue.worker import Message, TrainingWorker

DEFAULT_OUT_DIR = Path("data") / "free_turns"
DEFAULT_TRAIN_TURNS = 200
TICK_MS = 100
LOG_LINES_KEPT = 1200


def load_trained_model(model_path: str):  # type: ignore[no-untyped-def]
    """The Boca generator on a local checkpoint folder. Imported here: torch is optional."""
    from caso_training.dialogue.boca import QwenGenerator

    return QwenGenerator(model_path)  # checks the folder first; never the hub for a path


class AutoTrainingWindow:
    def __init__(
        self,
        root: tk.Tk,
        out_dir: Path,
        minutes: float,
        turns_per_minute: float,
        probe_every: int,
    ) -> None:
        self.root = root
        self.out_dir = out_dir.expanduser().resolve()
        self.minutes = minutes
        self.turns_per_minute = turns_per_minute
        self.probe_every = probe_every
        self.generated: GeneratedCase | None = None
        self.clock: SessionClock | None = None
        self.worker: TrainingWorker | None = None
        self.stop_event = threading.Event()
        self.messages: queue.Queue[Message] = queue.Queue()
        self.running = False

        root.title(f"Caso Aberto: treino automático ({MARKER})")
        root.geometry("1000x900")

        ttk.Label(
            root,
            text=f"Treino automático com caso gerado ({MARKER}): respostas conferidas com as regras do jogo",
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w", padx=10, pady=(10, 0))
        out_row = ttk.Frame(root)
        out_row.pack(fill="x", padx=10)
        self.out_var = tk.StringVar(value=f"Saída (caminho completo): {self.out_dir}")
        ttk.Label(out_row, textvariable=self.out_var, font=("Segoe UI", 9)).pack(side="left")
        self.out_btn = ttk.Button(
            out_row, text="Escolher pasta de saída", command=self.choose_out_dir
        )
        self.out_btn.pack(side="right")

        case_frame = ttk.LabelFrame(root, text="1. Caso")
        case_frame.pack(fill="x", padx=10, pady=6)
        ttk.Label(case_frame, text="Seed inicial").grid(row=0, column=0, sticky="w", padx=6, pady=4)
        self.seed_entry = ttk.Entry(case_frame, width=10)
        self.seed_entry.insert(0, "1")
        self.seed_entry.grid(row=0, column=1, sticky="w", padx=6)
        self.gen_btn = ttk.Button(case_frame, text="Gerar caso", command=self.make_case)
        self.gen_btn.grid(row=0, column=2, sticky="w", padx=6)
        self.case_text = tk.Text(case_frame, height=16, wrap="word", font=("Consolas", 9))
        self.case_text.grid(row=1, column=0, columnspan=3, sticky="we", padx=6, pady=(0, 6))
        self.case_text.config(state="disabled")
        case_frame.columnconfigure(0, weight=1)

        model = ttk.LabelFrame(root, text="2. Respostas")
        model.pack(fill="x", padx=10, pady=6)
        self.use_model = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            model,
            text="Respostas do modelo treinado (desmarcado: templates)",
            variable=self.use_model,
        ).grid(row=0, column=0, columnspan=3, sticky="w", padx=6, pady=(4, 2))
        ttk.Label(model, text="Pasta do checkpoint").grid(row=1, column=0, sticky="w", padx=6)
        self.model_var = tk.StringVar(value=str(DEFAULT_MODEL_PATH))
        ttk.Entry(model, textvariable=self.model_var, width=80).grid(
            row=1, column=1, sticky="we", padx=6
        )
        ttk.Button(model, text="Escolher pasta do modelo", command=self.choose_model_dir).grid(
            row=1, column=2, sticky="w", padx=6
        )
        self.model_loaded_var = tk.StringVar(
            value="Modelo que responde: templates (nenhum modelo carregado)"
        )
        ttk.Label(model, textvariable=self.model_loaded_var, wraplength=900).grid(
            row=2, column=0, columnspan=3, sticky="w", padx=6, pady=(0, 6)
        )
        model.columnconfigure(1, weight=1)

        train = ttk.LabelFrame(root, text="3. Treino")
        train.pack(fill="x", padx=10, pady=6)
        ttk.Label(train, text="Perguntas a gerar").grid(row=0, column=0, sticky="w", padx=6, pady=4)
        self.count_entry = ttk.Entry(train, width=10)
        self.count_entry.insert(0, str(DEFAULT_TRAIN_TURNS))
        self.count_entry.grid(row=0, column=1, sticky="w", padx=6)
        self.train_btn = ttk.Button(
            train, text="Treinar", command=self.start_training, state="disabled"
        )
        self.train_btn.grid(row=0, column=2, sticky="w", padx=6)
        self.stop_btn = ttk.Button(train, text="Parar", command=self.stop, state="disabled")
        self.stop_btn.grid(row=0, column=3, sticky="w", padx=6)
        self.elapsed_var = tk.StringVar(value="Decorrido: 00:00")
        self.remaining_var = tk.StringVar(value=f"Restante: {clock_text(minutes * 60.0)}")
        ttk.Label(train, textvariable=self.elapsed_var, font=("Segoe UI", 11, "bold")).grid(
            row=0, column=4, sticky="w", padx=16
        )
        ttk.Label(train, textvariable=self.remaining_var, font=("Segoe UI", 11, "bold")).grid(
            row=0, column=5, sticky="w"
        )
        self.counts_var = tk.StringVar(value="Turnos: 0 · aprovados: 0 · reprovados: 0")
        ttk.Label(train, textvariable=self.counts_var).grid(
            row=1, column=0, columnspan=6, sticky="w", padx=6, pady=(0, 2)
        )
        self.files_var = tk.StringVar(value="Arquivos: ainda não gravados")
        ttk.Label(train, textvariable=self.files_var, wraplength=950).grid(
            row=2, column=0, columnspan=6, sticky="w", padx=6, pady=(0, 6)
        )

        ttk.Label(root, text="Últimos turnos", font=("Segoe UI", 11, "bold")).pack(
            anchor="w", padx=10
        )
        self.log_text = tk.Text(
            root, height=12, wrap="word", font=("Consolas", 9), state="disabled"
        )
        self.log_text.pack(fill="both", expand=True, padx=10, pady=(0, 6))

        self.status = tk.StringVar(value="Gere um caso para começar.")
        ttk.Label(root, textvariable=self.status, wraplength=950).pack(
            anchor="w", padx=10, pady=(0, 8)
        )

        self.tick()

    # --- folders ---------------------------------------------------------------

    def choose_out_dir(self) -> None:
        if self.running:
            self.status.set("Um treino está rodando. Pare antes de trocar a pasta.")
            return
        chosen = filedialog.askdirectory(
            parent=self.root, initialdir=str(self.out_dir), title="Pasta de saída do treino"
        )
        if not chosen:
            return
        self.out_dir = Path(chosen).resolve()
        self.out_var.set(f"Saída (caminho completo): {self.out_dir}")
        self.status.set(f"Pasta de saída: {self.out_dir}")

    def choose_model_dir(self) -> None:
        chosen = filedialog.askdirectory(
            parent=self.root, initialdir=self.model_var.get(), title="Pasta do checkpoint treinado"
        )
        if chosen:
            self.model_var.set(str(Path(chosen).resolve()))

    # --- case ------------------------------------------------------------------

    def make_case(self) -> None:
        if self.running:
            self.status.set("Um treino está rodando. Pare antes de gerar outro caso.")
            return
        try:
            seed = int(self.seed_entry.get().strip())
            generated = generate_case(seed)
            path = write_case(generated, self.out_dir)
        except (ValueError, SessionError) as exc:
            self.status.set(f"Caso não gerado: {exc}")
            return
        self.generated = generated
        self.case_text.config(state="normal")
        self.case_text.delete("1.0", "end")
        self.case_text.insert(
            "end", describe_case(generated.document["spec"], generated.document.get("lore"))
        )
        self.case_text.config(state="disabled")
        self.train_btn.config(state="normal")
        self.status.set(f"Caso seed {generated.seed:05d} gravado em: {path}")

    # --- training --------------------------------------------------------------

    def start_training(self) -> None:
        if self.generated is None or self.running:
            return
        try:
            target = int(self.count_entry.get().strip())
            if target <= 0:
                raise ValueError
        except ValueError:
            self.status.set("Perguntas a gerar: digite um número inteiro positivo.")
            return
        model_path = self.model_var.get().strip()
        if self.use_model.get() and not Path(model_path).is_dir():
            self.status.set(f"pasta do modelo não encontrada: {model_path}")
            return
        self.clock = SessionClock(self.minutes * 60.0)
        self.clock.start()
        self.stop_event = threading.Event()
        self.messages = queue.Queue()
        load = (lambda: load_trained_model(model_path)) if self.use_model.get() else None
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.worker = TrainingWorker(
            self.generated.case,
            self.out_dir,
            stamp,
            target,
            self.clock,
            self.probe_every,
            self.turns_per_minute,
            self.messages,
            self.stop_event,
            load_model=load,
        )
        self.running = True
        self.train_btn.config(state="disabled")
        self.gen_btn.config(state="disabled")
        self.out_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.worker.start()
        self.status.set("Treino iniciado em segundo plano.")

    def stop(self) -> None:
        if not self.running:
            return
        self.stop_event.set()
        self.status.set("Parando... o turno atual termina e os arquivos ficam gravados.")

    def finish(self, text: str) -> None:
        self.running = False
        self.train_btn.config(state="normal")
        self.gen_btn.config(state="normal")
        self.out_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.status.set(text)

    # --- messages from the worker (only this thread touches the widgets) -------

    def _append_log_lines(self, blocks: list[str]) -> None:
        self.log_text.config(state="normal")
        for block in blocks:
            self.log_text.insert("end", block + "\n")
        excess = int(self.log_text.index("end-1c").split(".")[0]) - LOG_LINES_KEPT
        if excess > 0:
            self.log_text.delete("1.0", f"{excess + 1}.0")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _drain(self) -> None:
        while True:
            try:
                kind, payload = self.messages.get_nowait()
            except queue.Empty:
                return
            if kind == "status" and isinstance(payload, str):
                self.status.set(payload)
            elif kind == "loaded" and isinstance(payload, str):
                self.model_loaded_var.set(f"Modelo que responde: {payload}")
            elif kind == "started" and isinstance(payload, str):
                self.files_var.set(f"Arquivos (caminho completo): {payload}")
            elif kind == "lines" and isinstance(payload, list):
                self._append_log_lines([str(x) for x in payload])
            elif kind == "counts" and isinstance(payload, str):
                self.counts_var.set(payload)
            elif kind == "done" and isinstance(payload, str):
                self.finish(payload)

    # --- clock -----------------------------------------------------------------

    def tick(self) -> None:
        self._drain()
        if self.clock is not None:
            self.elapsed_var.set(f"Decorrido: {clock_text(self.clock.elapsed())}")
            self.remaining_var.set(f"Restante: {clock_text(self.clock.remaining())}")
        self.root.after(TICK_MS, self.tick)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Automatic training screen (SAMPLE).")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--minutes", type=float, default=DEFAULT_SESSION_MINUTES)
    parser.add_argument("--turns-per-minute", type=float, default=DEFAULT_TURNS_PER_MINUTE)
    parser.add_argument("--probe-every", type=int, default=DEFAULT_PROBE_EVERY)
    args = parser.parse_args(argv)
    root = tk.Tk()
    AutoTrainingWindow(root, args.out_dir, args.minutes, args.turns_per_minute, args.probe_every)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
