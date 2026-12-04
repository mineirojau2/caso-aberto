"""Tela para gerar as respostas da Boca v0 na amostra fixa de 200 pares.

Ao abrir, a tela só lê e confere os arquivos, a amostra e o modelo. Nada é carregado nem
gerado. A geração começa só quando o botão Iniciar é apertado.

Uso (na pasta que tem models/):
    python tools/boca_v0_eval/screen.py --root "C:\\...\\caso-aberto" --val "...\\validation_chat.jsonl" --struct "...\\train_combined_seeds0_to_100500.validation.jsonl"
"""

from __future__ import annotations

import argparse
import queue
import threading
import traceback
from pathlib import Path

import boca_v0_eval as core


def _gui(root: Path, val_path: Path, struct_path: Path, out_dir: Path) -> None:
    import tkinter as tk
    from tkinter import scrolledtext

    win = tk.Tk()
    win.title("Boca v0: gerar respostas da amostra")
    win.geometry("760x560")

    tk.Label(win, text="Boca v0 (Qwen2.5-0.5B-Instruct, fp32, greedy): 200 pares da amostra fixa",
             font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=12, pady=(12, 4))
    paths = tk.Label(win, justify="left", anchor="w",
                     text=f"Validação: {val_path}\nEstruturado: {struct_path}\nSaída: {out_dir}")
    paths.pack(anchor="w", padx=12)

    log = scrolledtext.ScrolledText(win, height=20, wrap="word", font=("Consolas", 10))
    log.pack(fill="both", expand=True, padx=12, pady=8)

    buttons = tk.Frame(win)
    buttons.pack(fill="x", padx=12, pady=(0, 12))
    recheck_btn = tk.Button(buttons, text="Conferir de novo")
    recheck_btn.pack(side="left")
    start_btn = tk.Button(buttons, text="Iniciar", state="disabled", width=14)
    start_btn.pack(side="right")
    status = tk.Label(buttons, text="Conferindo…", anchor="w")
    status.pack(side="left", padx=12)

    events: "queue.Queue[tuple[str, object]]" = queue.Queue()
    running = {"busy": False}

    def write(text: str) -> None:
        log.insert("end", text + "\n")
        log.see("end")

    def check_worker() -> None:
        try:
            items = core.preflight(root, val_path, struct_path, out_dir)
            events.put(("preflight", items))
        except Exception:  # shown in the log, never silent
            events.put(("error", traceback.format_exc()))

    def start_check() -> None:
        if running["busy"]:
            return
        running["busy"] = True
        start_btn.config(state="disabled")
        status.config(text="Conferindo…")
        log.delete("1.0", "end")
        threading.Thread(target=check_worker, daemon=True).start()

    def show_preflight(items: list[core.Item]) -> None:
        running["busy"] = False
        write("Conferência (só leitura, nada foi carregado nem gerado):")
        for it in items:
            mark = "OK  " if it.ok else ("FALTA" if it.blocking else "AVISO")
            write(f"[{mark}] {it.name}: {it.detail}")
        if core.can_start(items):
            status.config(text="Pronto. Aperte Iniciar para gerar.")
            start_btn.config(state="normal")
        else:
            status.config(text="Não pode começar: corrija os itens FALTA e confira de novo.")

    def start_run() -> None:
        if running["busy"]:
            return
        running["busy"] = True
        start_btn.config(state="disabled")
        recheck_btn.config(state="disabled")
        status.config(text="Carregando o modelo…")
        write("Iniciando a geração (CPU, fp32, greedy).")

        def run_worker() -> None:
            try:
                gen = core.QwenFp32Generator()
                events.put(("log", f"Modelo carregado: {gen.name}"))
                summary = core.run(val_path, struct_path, out_dir, gen, progress=lambda m: events.put(("progress", m)))
                events.put(("done", summary))
            except Exception:
                events.put(("error", traceback.format_exc()))

        threading.Thread(target=run_worker, daemon=True).start()

    def pump() -> None:
        try:
            while True:
                kind, payload = events.get_nowait()
                if kind == "preflight":
                    show_preflight(payload)  # type: ignore[arg-type]
                elif kind == "log":
                    write(str(payload))
                elif kind == "progress":
                    status.config(text=str(payload))
                elif kind == "done":
                    s = payload  # type: ignore[assignment]
                    running["busy"] = False
                    recheck_btn.config(state="normal")
                    write(f"Pronto em {s['seconds']} s: {s['sample_size']} pares.")  # type: ignore[index]
                    write(f"Checagens (contagem sobre {s['sample_size']}):")  # type: ignore[index]
                    for k, v in s["counts"].items():  # type: ignore[index]
                        write(f"  {k}: {v}")
                    write(f"  média de palavras: {s['mean_words']}")  # type: ignore[index]
                    write(f"Arquivos: {s['replies_path']} e {s['checks_path']}")  # type: ignore[index]
                    status.config(text="Concluído.")
                elif kind == "error":
                    running["busy"] = False
                    recheck_btn.config(state="normal")
                    write("ERRO:\n" + str(payload))
                    status.config(text="Erro. Veja o log.")
                    start_btn.config(state="normal" if core.can_start(core.preflight(root, val_path, struct_path, out_dir)) else "disabled")
        except queue.Empty:
            pass
        win.after(100, pump)

    recheck_btn.config(command=start_check)
    start_btn.config(command=start_run)
    win.after(100, pump)
    win.after(200, start_check)
    win.mainloop()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".", help="pasta que contém models/")
    ap.add_argument("--val", default=None, help="validation_chat.jsonl (padrão: models/SYNTHETIC_sft_combined_split_v0/data/)")
    ap.add_argument("--struct", default=None, help="arquivo de validação estruturado (padrão: split_by_case_seed20261203/)")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    out_dir = root / core.OUT_DIR_NAME
    val_path = Path(args.val).resolve() if args.val else root / "models" / "SYNTHETIC_sft_combined_split_v0" / "data" / core.VAL_FILE
    struct_path = Path(args.struct).resolve() if args.struct else root / "split_by_case_seed20261203" / core.STRUCT_FILE
    _gui(root, val_path, struct_path, out_dir)


if __name__ == "__main__":
    main()
