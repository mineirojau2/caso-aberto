"""SYNTHETIC_sft_v0_gpu_full on the fixed 200-pair sample, with the same checks as Boca v0.

Reuses the sample, the checks and the file handling of tools/boca_v0_eval (core). What changes:
- the model is the GPU full SFT checkpoint on disk (default: checkpoint_epoch_2), loaded from a
  local folder, never downloaded;
- the prompt is the SFT prompt itself: the system and user messages of validation_chat.jsonl,
  without the reference reply (the same as eval_run.py, generate_all).

Decoding: fp32, CPU, greedy, max_new_tokens=120 (MAX_NEW of the eval harness).

Outputs in models/eval_SYNTHETIC_sft_combined_split_v0/:
- replies_gpu_full.jsonl, checks_gpu_full.jsonl, summary_gpu_full.json

Opening the screen only reads and checks the files. Nothing is loaded or generated until Iniciar.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import queue
import sys
import threading
import time
import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "boca_v0_eval"))

import boca_v0_eval as core  # noqa: E402  (sample, checks and file helpers)

MODEL_REL = Path("models") / "SYNTHETIC_sft_v0_gpu_full" / "checkpoint_epoch_2"
MODEL_LABEL = "SYNTHETIC_sft_v0_gpu_full"
REPLIES_FILE = "replies_gpu_full.jsonl"
CHECKS_FILE = "checks_gpu_full.jsonl"
SUMMARY_FILE = "summary_gpu_full.json"
REQUIRED_MODEL_FILES = ("config.json", "model.safetensors", "tokenizer.json")


def sft_messages(rec: dict[str, Any]) -> list[dict[str, str]]:
    """The SFT prompt: system and user of the pair, without the reference reply."""
    msgs = rec["messages"]
    if msgs[-1]["role"] != "assistant":
        raise ValueError(f"{rec['pair_id']}: the last message must be the reference reply")
    return [{"role": m["role"], "content": m["content"]} for m in msgs[:-1]]


@dataclass(frozen=True)
class Item:
    name: str
    ok: bool
    detail: str
    blocking: bool = True


def preflight(model_dir: Path, val_path: Path, out_dir: Path) -> list[Item]:
    """Read only: files, sample and prompt shape. Nothing is loaded or generated."""
    items: list[Item] = []
    recs: list[dict[str, Any]] = []

    if val_path.exists():
        recs = core.load_validation(val_path)
        items.append(Item("Arquivo de validação", len(recs) == core.EXPECTED_VAL_PAIRS,
                          f"{val_path.name}: {len(recs)} pares, sha256 {core.sha256_of(val_path)[:12]}"))
    else:
        items.append(Item("Arquivo de validação", False, f"não encontrado: {val_path}"))

    sample_path = out_dir / core.SAMPLE_FILE
    picked: list[dict[str, Any]] = []
    if sample_path.exists():
        sample = core.load_sample(sample_path)
        cases = {s["case"] for s in sample}
        items.append(Item("Amostra fixa", len(sample) == core.N_SAMPLE and len(cases) == core.N_SAMPLE,
                          f"{sample_path.name}: {len(sample)} pares, {len(cases)} casos"))
        if recs:
            try:
                picked = core.sample_records(recs, sample)
                items.append(Item("Pares da amostra no arquivo", True, f"{len(picked)} pares batem com as linhas"))
            except ValueError as exc:
                items.append(Item("Pares da amostra no arquivo", False, str(exc)))
    else:
        items.append(Item("Amostra fixa", False, f"não encontrada: {sample_path}"))

    if picked:
        bad: list[str] = []
        for rec in picked:
            try:
                msgs = sft_messages(rec)
                if msgs[0]["role"] != "system" or msgs[-1]["role"] != "user":
                    bad.append(f"{rec['pair_id']}: ordem de papéis {[m['role'] for m in msgs]}")
            except (ValueError, KeyError) as exc:
                bad.append(str(exc))
        items.append(Item("Prompt do SFT (sistema e usuário)", not bad,
                          f"{len(picked) - len(bad)} de {len(picked)} ok" + (f"; primeiros erros: {bad[:3]}" if bad else "")))
        venues_n = len(core.venues_of(recs))
        items.append(Item("Lugares da cena para a checagem", venues_n > 0, f"{venues_n} lugares"))

    missing = [f for f in REQUIRED_MODEL_FILES if not (model_dir / f).exists()]
    items.append(Item("Pesos do modelo no disco", not missing,
                      f"{model_dir}" if not missing else f"{model_dir}: faltam {', '.join(missing)}"))

    for mod in ("torch", "transformers"):
        found = importlib.util.find_spec(mod) is not None
        items.append(Item(f"Biblioteca {mod}", found, "instalada" if found else "não instalada"))

    existing = out_dir / CHECKS_FILE
    items.append(Item("Saída", True,
                      f"{out_dir}" + (f"; {CHECKS_FILE} já existe e será substituído" if existing.exists() else ""),
                      blocking=False))
    return items


def can_start(items: list[Item]) -> bool:
    return all(i.ok for i in items if i.blocking)


class SftFp32Generator:
    """The GPU checkpoint loaded from a local folder, fp32 on CPU, greedy. Torch loads here only."""

    def __init__(self, model_dir: Path) -> None:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self._torch = torch
        self._tok = AutoTokenizer.from_pretrained(str(model_dir), local_files_only=True)
        self._model = AutoModelForCausalLM.from_pretrained(str(model_dir), local_files_only=True, torch_dtype=torch.float32)
        self._model.eval()
        self.name = f"{MODEL_LABEL} ({model_dir.name}, transformers fp32, CPU, greedy)"

    def generate(self, messages: list[dict[str, str]], max_new_tokens: int) -> tuple[str, int, bool]:
        tok = self._tok
        text = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = tok(text, return_tensors="pt", add_special_tokens=False)
        with self._torch.no_grad():
            out = self._model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id,
                eos_token_id=tok.eos_token_id,
            )
        new = out[0, inputs["input_ids"].shape[1]:]
        hit_eos = bool(new.numel() and new[-1].item() == tok.eos_token_id)
        reply = str(tok.decode(new, skip_special_tokens=True)).strip()
        return reply, int(new.numel()), hit_eos


def run(val_path: Path, out_dir: Path, generator: Any,
        progress: Callable[[str], None] = lambda _msg: None) -> dict[str, Any]:
    """Generate replies for the sample and write replies, checks and a summary."""
    recs = core.load_validation(val_path)
    sample = core.load_sample(out_dir / core.SAMPLE_FILE)
    picked = core.sample_records(recs, sample)
    venues = core.venues_of(recs)
    out_dir.mkdir(parents=True, exist_ok=True)

    replies: list[dict[str, Any]] = []
    started = time.perf_counter()
    for k, rec in enumerate(picked, start=1):
        reply, n_new, hit_eos = generator.generate(sft_messages(rec), core.MAX_NEW)
        replies.append({
            "pair_id": rec["pair_id"],
            "case": rec["pair_id"].rsplit("-", 1)[0],
            "reply": reply,
            "n_new_tokens": n_new,
            "hit_max_tokens": (not hit_eos) and n_new >= core.MAX_NEW,
            "reference": rec["messages"][-1]["content"],
        })
        progress(f"{MODEL_LABEL} {k} / {len(picked)}")

    rep_path = out_dir / REPLIES_FILE
    with rep_path.open("w", encoding="utf-8") as fh:
        for row in replies:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    rec_by_id = {r["pair_id"]: r for r in picked}
    counts = {k: 0 for k in core.CHECK_KEYS}
    words_total = 0
    chk_path = out_dir / CHECKS_FILE
    with chk_path.open("w", encoding="utf-8") as fh:
        for row in replies:
            c = core.checks(row, rec_by_id[row["pair_id"]], venues)
            for k in core.CHECK_KEYS:
                counts[k] += int(bool(c[k]))
            words_total += c["words"]
            fh.write(json.dumps({"pair_id": row["pair_id"], **c}, ensure_ascii=False) + "\n")

    n = len(replies)
    summary = {
        "model": MODEL_LABEL,
        "checkpoint": str(MODEL_REL.as_posix()),
        "sample_size": n,
        "counts": counts,
        "mean_words": round(words_total / n, 1) if n else 0.0,
        "seconds": round(time.perf_counter() - started, 1),
        "replies_path": str(rep_path),
        "checks_path": str(chk_path),
    }
    (out_dir / SUMMARY_FILE).write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def _gui(model_dir: Path, val_path: Path, out_dir: Path) -> None:
    import tkinter as tk
    from tkinter import scrolledtext

    win = tk.Tk()
    win.title("SYNTHETIC_sft_v0_gpu_full: avaliação na amostra")
    win.geometry("760x560")

    tk.Label(win, text="SYNTHETIC_sft_v0_gpu_full (fp32, CPU, greedy): 200 pares da amostra fixa",
             font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=12, pady=(12, 4))
    tk.Label(win, justify="left", anchor="w",
             text=f"Modelo: {model_dir}\nValidação: {val_path}\nSaída: {out_dir}").pack(anchor="w", padx=12)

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
            events.put(("preflight", preflight(model_dir, val_path, out_dir)))
        except Exception:
            events.put(("error", traceback.format_exc()))

    def start_check() -> None:
        if running["busy"]:
            return
        running["busy"] = True
        start_btn.config(state="disabled")
        status.config(text="Conferindo…")
        log.delete("1.0", "end")
        threading.Thread(target=check_worker, daemon=True).start()

    def show_preflight(items: list[Item]) -> None:
        running["busy"] = False
        write("Conferência (só leitura, nada foi carregado nem gerado):")
        for it in items:
            mark = "OK  " if it.ok else ("FALTA" if it.blocking else "AVISO")
            write(f"[{mark}] {it.name}: {it.detail}")
        if can_start(items):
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
                gen = SftFp32Generator(model_dir)
                events.put(("log", f"Modelo carregado: {gen.name}"))
                summary = run(val_path, out_dir, gen, progress=lambda m: events.put(("progress", m)))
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
    ap.add_argument("--model", default=None,
                    help="pasta do checkpoint (padrão: models/SYNTHETIC_sft_v0_gpu_full/checkpoint_epoch_2)")
    ap.add_argument("--val", default=None,
                    help="validation_chat.jsonl (padrão: models/SYNTHETIC_sft_combined_split_v0/data/)")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    out_dir = root / core.OUT_DIR_NAME
    model_dir = Path(args.model).resolve() if args.model else root / MODEL_REL
    val_path = (Path(args.val).resolve() if args.val
                else root / "models" / "SYNTHETIC_sft_combined_split_v0" / "data" / core.VAL_FILE)
    _gui(model_dir, val_path, out_dir)


if __name__ == "__main__":
    main()
