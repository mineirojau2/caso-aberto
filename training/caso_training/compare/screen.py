"""Windows screen for the Fase 5 comparison, on tkinter from the standard Python.

Same pattern as the other run screens: it reads and checks the files when it opens, and
nothing runs until the person presses "Iniciar comparação". It never loads a model and
never generates text; it only reads the per-pair check files and writes the table.

Usage (from training/, on the PC that has the evaluation folder):
    python -m caso_training.compare.screen --eval-dir models/eval_SYNTHETIC_sft_combined_split_v0 --out-dir models/comparacao_SYNTHETIC_v0
"""

from __future__ import annotations

import argparse
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from caso_training.compare.compare import (
    CHECK_KEYS,
    REQUIRED_SYSTEMS,
    CompareError,
    build_comparison,
    inspect_inputs,
    write_outputs,
)

DEFAULT_EVAL_DIR = Path("models") / "eval_SYNTHETIC_sft_combined_split_v0"
DEFAULT_OUT_DIR = Path("models") / "comparacao_SYNTHETIC_v0"


class CompareWindow:
    def __init__(self, root: tk.Tk, eval_dir: Path, out_dir: Path) -> None:
        self.root = root
        self.eval_dir = eval_dir
        self.out_dir = out_dir
        root.title("Caso Aberto: comparação SYNTHETIC v0")
        root.geometry("1000x700")

        ttk.Label(
            root,
            text="Comparação SYNTHETIC v0: SFT combinado x Boca v0 x modelo geral",
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w", padx=10, pady=(10, 0))
        ttk.Label(root, text=f"Pasta da avaliação: {eval_dir}", font=("Segoe UI", 9)).pack(
            anchor="w", padx=10
        )
        ttk.Label(root, text=f"Saída: {out_dir}", font=("Segoe UI", 9)).pack(anchor="w", padx=10)

        ttk.Label(root, text="Entradas", font=("Segoe UI", 11, "bold")).pack(
            anchor="w", padx=10, pady=(10, 0)
        )
        self.inputs_text = tk.Text(
            root, height=7, wrap="word", font=("Consolas", 9), state="disabled"
        )
        self.inputs_text.pack(fill="x", padx=10)

        buttons = ttk.Frame(root)
        buttons.pack(fill="x", padx=10, pady=8)
        self.start_btn = ttk.Button(
            buttons, text="Iniciar comparação", command=self.start, state="disabled"
        )
        self.start_btn.pack(side="left")
        ttk.Button(buttons, text="Reler arquivos", command=self.check_inputs).pack(
            side="left", padx=8
        )

        ttk.Label(
            root,
            text="Tabela de checagens (frações sobre a mesma amostra de 200 pares)",
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor="w", padx=10)
        columns = ("checagem", "sft", "general", "boca")
        self.table = ttk.Treeview(root, columns=columns, show="headings", height=13)
        for col, title, width in (
            ("checagem", "Checagem", 260),
            ("sft", "SFT combinado (época 2)", 230),
            ("general", "Modelo geral, mesmo tamanho", 230),
            ("boca", "Boca v0", 230),
        ):
            self.table.heading(col, text=title)
            self.table.column(col, width=width, anchor="w")
        self.table.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.status = tk.StringVar(value="")
        ttk.Label(root, textvariable=self.status).pack(anchor="w", padx=10, pady=(0, 8))
        self.check_inputs()

    def check_inputs(self) -> None:
        """Read-only: shows what is there and enables Start only when the two required systems are valid."""
        statuses = inspect_inputs(self.eval_dir)
        lines = [f"[{'OK' if s.ok else 'FALTA'}] {s.label}: {s.detail}" for s in statuses]
        self.inputs_text.config(state="normal")
        self.inputs_text.delete("1.0", "end")
        self.inputs_text.insert("1.0", "\n".join(lines))
        self.inputs_text.config(state="disabled")
        required_ok = all(s.ok for s in statuses if s.key in REQUIRED_SYSTEMS or s.key == "sample")
        self.start_btn.config(state="normal" if required_ok else "disabled")
        self.status.set(
            "Pronto para comparar. Nada foi executado ainda."
            if required_ok
            else "Faltam arquivos obrigatórios. Veja a lista acima."
        )

    def start(self) -> None:
        if not messagebox.askyesno(
            "Iniciar comparação",
            "Ler os arquivos da avaliação e gravar a tabela em "
            f"{self.out_dir}? Nenhum modelo é executado.",
        ):
            return
        try:
            comparison = build_comparison(self.eval_dir)
            written = write_outputs(comparison, self.out_dir)
        except (CompareError, OSError) as exc:
            messagebox.showerror("Iniciar comparação", str(exc))
            return
        self.fill_table(comparison.rows())
        note = f"Gravado em {self.out_dir.name}: {', '.join(p.name for p in written)}."
        if comparison.missing:
            note += " Boca v0 ainda não gerada: coluna marcada como 'não gerado'."
        self.status.set(note)

    def fill_table(self, rows: list[list[str]]) -> None:
        self.table.delete(*self.table.get_children())
        for row in rows:
            self.table.insert("", "end", values=row)
        assert len(rows) == len(CHECK_KEYS) + 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Comparison screen for the Fase 5 micro-model (SYNTHETIC)."
    )
    parser.add_argument("--eval-dir", type=Path, default=DEFAULT_EVAL_DIR)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = parser.parse_args(argv)
    root = tk.Tk()
    CompareWindow(root, args.eval_dir, args.out_dir)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
