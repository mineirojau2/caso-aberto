"""Windows screen for the teacher run (distillation, step 2): pick the folders, press Start.

Nothing starts by itself. Start asks for a confirmation, then runs the generator in a background
thread on the PC GPU (llama-cpp-python, every layer on the GPU). The window reads progress
messages on a timer, so it keeps responding while the model loads. The output folder must be
empty or new.

Usage (from training/, PowerShell):
    uv run python -m caso_training.free_gen.screen
"""

from __future__ import annotations

import argparse
import functools
import queue
import sys
import threading
from pathlib import Path

from caso_training.free_gen.generate import (
    DEFAULT_CASES,
    DEFAULT_N_GPU_LAYERS,
    DEFAULT_START_SEED,
    LlamaTeacher,
    cases_from_seeds,
    run_generation,
)


def start_problem(model_dir: str, out_dir: str, start_seed: str, cases: str) -> str | None:
    """Why the run must not start, in Portuguese, or None when the inputs are fine."""
    if not model_dir.strip() or not Path(model_dir).is_dir():
        return "Pasta do modelo não encontrada."
    if not out_dir.strip():
        return "Escolha a pasta de saída."
    out = Path(out_dir)
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        return "A pasta de saída já tem arquivos. Escolha uma pasta vazia ou nova."
    for label, value in (("Semente inicial", start_seed), ("Casos", cases)):
        if not value.strip().isdigit() or int(value) == 0 and label == "Casos":
            return f"{label}: use um número inteiro (Casos maior que zero)."
    return None


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title("Caso Aberto: geração com o professor 7B (GPU)")
    frame = ttk.Frame(root, padding=12)
    frame.grid(sticky="nsew")
    model_var = tk.StringVar()
    out_var = tk.StringVar()
    seed_var = tk.StringVar(value=str(DEFAULT_START_SEED))
    cases_var = tk.StringVar(value=str(DEFAULT_CASES))
    status_var = tk.StringVar(value="Parado. Nada foi iniciado.")
    messages: queue.Queue[str] = queue.Queue()

    def browse(var: tk.StringVar) -> None:
        chosen = filedialog.askdirectory()
        if chosen:
            var.set(chosen)

    rows = (
        ("Pasta do modelo 7B (GGUF)", model_var, True),
        ("Pasta de saída (vazia ou nova)", out_var, True),
        ("Semente inicial", seed_var, False),
        ("Casos", cases_var, False),
    )
    for row, (label, var, browsable) in enumerate(rows):
        ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=2)
        ttk.Entry(frame, textvariable=var, width=60).grid(row=row, column=1, pady=2)
        if browsable:
            ttk.Button(frame, text="Procurar", command=functools.partial(browse, var)).grid(
                row=row, column=2, padx=4
            )
    ttk.Label(frame, textvariable=status_var).grid(
        row=4, column=0, columnspan=3, sticky="w", pady=6
    )

    def worker(model: str, out: str, seed: int, count: int) -> None:
        try:
            cases, rejected = cases_from_seeds(seed, count)
            messages.put(f"{len(cases)} casos verificados; carregando o modelo na GPU...")
            teacher = LlamaTeacher(Path(model), n_gpu_layers=DEFAULT_N_GPU_LAYERS)
            manifest = run_generation(
                cases, teacher, Path(out), cases_rejected=rejected, progress=messages.put
            )
            screen = manifest["screen"]
            messages.put(
                f"FIM: {screen['accepted']} aceitas, {screen['rejected']} recusadas. Saída: {out}"
            )
        except (ValueError, OSError) as exc:
            messages.put(f"ERRO: {exc}")

    def start() -> None:
        problem = start_problem(model_var.get(), out_var.get(), seed_var.get(), cases_var.get())
        if problem:
            messagebox.showwarning("Não iniciado", problem)
            return
        if not messagebox.askyesno(
            "Confirmar", "Iniciar a geração na GPU? Ela pode levar horas e usa a pasta de saída."
        ):
            return
        start_button.configure(state="disabled")
        status_var.set("Rodando...")
        threading.Thread(
            target=worker,
            args=(model_var.get(), out_var.get(), int(seed_var.get()), int(cases_var.get())),
            daemon=True,
        ).start()

    start_button = ttk.Button(frame, text="Iniciar geração", command=start)
    start_button.grid(row=5, column=0, sticky="w")

    def poll() -> None:
        while True:
            try:
                text = messages.get_nowait()
            except queue.Empty:
                break
            status_var.set(text)
            if text.startswith(("FIM", "ERRO")):
                start_button.configure(state="normal")
        root.after(300, poll)

    root.after(300, poll)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
