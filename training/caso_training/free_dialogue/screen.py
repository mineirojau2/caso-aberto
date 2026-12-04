"""Windows screen for the free-question training run, on tkinter from the standard Python.

Same pattern as the other run screens: it reads the case file when it opens, and nothing is
recorded until the person presses "Iniciar sessão". The screen never loads a model: the answer
is typed or pasted by the person, then checked with the phone's checks and recorded.

Usage (from training/, on the PC):
    python -m caso_training.free_dialogue.screen --case ../engine/sample/src/main/assets/dialogue/case_seed3.json --minutes 30 --out-dir data/free_turns
"""

from __future__ import annotations

import argparse
import sys
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import ttk
from typing import Literal

from caso_training.free_dialogue.session import (
    DEFAULT_SESSION_MINUTES,
    MARKER,
    CaseFile,
    SessionClock,
    SessionError,
    TurnLog,
    check_answer,
    clock_text,
    KIND_PLACE_OR_TIME,
    QUESTION_KINDS,
    expected_for,
    load_case,
    make_turn,
    parse_minutes,
)

DEFAULT_CASE = (
    Path("..") / "engine" / "sample" / "src" / "main" / "assets" / "dialogue" / "case_seed3.json"
)
DEFAULT_OUT_DIR = Path("data") / "free_turns"
TICK_MS = 500


class FreeQuestionWindow:
    def __init__(self, root: tk.Tk, case_path: Path, out_dir: Path, minutes: float) -> None:
        self.root = root
        self.case_path = case_path
        self.out_dir = out_dir
        self.case: CaseFile | None = None
        self.clock = SessionClock(minutes * 60.0)
        self.log: TurnLog | None = None
        self.turn_index = 0
        self.locked = False

        root.title(f"Caso Aberto: perguntas livres ({MARKER})")
        root.geometry("1000x760")

        ttk.Label(
            root,
            text=f"Treino com perguntas livres ({MARKER}): resposta conferida com as regras do jogo",
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w", padx=10, pady=(10, 0))
        ttk.Label(root, text=f"Caso: {case_path}", font=("Segoe UI", 9)).pack(anchor="w", padx=10)
        ttk.Label(root, text=f"Saída: {out_dir}", font=("Segoe UI", 9)).pack(anchor="w", padx=10)

        timer = ttk.Frame(root)
        timer.pack(fill="x", padx=10, pady=8)
        self.start_btn = ttk.Button(
            timer, text="Iniciar sessão", command=self.start, state="disabled"
        )
        self.start_btn.pack(side="left")
        self.elapsed_var = tk.StringVar(value="Decorrido: 00:00")
        self.remaining_var = tk.StringVar(value=f"Restante: {clock_text(self.clock.total_seconds)}")
        ttk.Label(timer, textvariable=self.elapsed_var, font=("Segoe UI", 11, "bold")).pack(
            side="left", padx=20
        )
        ttk.Label(timer, textvariable=self.remaining_var, font=("Segoe UI", 11, "bold")).pack(
            side="left"
        )

        ask = ttk.LabelFrame(root, text="Pergunta livre")
        ask.pack(fill="x", padx=10, pady=4)
        ttk.Label(ask, text="Suspeito").grid(row=0, column=0, sticky="w", padx=6, pady=4)
        self.suspect = ttk.Combobox(ask, state="readonly", width=24)
        self.suspect.grid(row=0, column=1, sticky="w", padx=6)
        ttk.Label(ask, text="Hora que a pergunta se refere (HH:MM)").grid(
            row=0, column=2, sticky="w", padx=6
        )
        self.minutes = ttk.Entry(ask, width=8)
        self.minutes.grid(row=0, column=3, sticky="w", padx=6)
        ttk.Label(ask, text="Pergunta (texto livre)").grid(
            row=1, column=0, sticky="w", padx=6, pady=4
        )
        self.question = ttk.Entry(ask, width=90)
        self.question.grid(row=1, column=1, columnspan=3, sticky="we", padx=6)
        ask.columnconfigure(1, weight=1)
        ttk.Label(ask, text="Tipo da pergunta").grid(row=2, column=0, sticky="w", padx=6, pady=4)
        self.kind_labels = {label: key for key, label in QUESTION_KINDS.items()}
        self.kind = ttk.Combobox(ask, state="readonly", width=90, values=list(self.kind_labels))
        self.kind.set(QUESTION_KINDS[KIND_PLACE_OR_TIME])
        self.kind.grid(row=2, column=1, columnspan=3, sticky="we", padx=6)
        self.rule_btn = ttk.Button(
            ask, text="Ver o que o suspeito deve dizer", command=self.show_rule
        )
        self.rule_btn.grid(row=3, column=1, sticky="w", padx=6, pady=4)
        self.rule_text = tk.StringVar(value="")
        ttk.Label(ask, textvariable=self.rule_text, wraplength=900).grid(
            row=4, column=0, columnspan=4, sticky="w", padx=6, pady=(0, 6)
        )

        answer = ttk.LabelFrame(root, text="Resposta (digitada ou colada)")
        answer.pack(fill="both", expand=True, padx=10, pady=4)
        self.answer = tk.Text(answer, height=5, wrap="word", font=("Segoe UI", 11))
        self.answer.pack(fill="x", padx=6, pady=6)
        buttons = ttk.Frame(answer)
        buttons.pack(fill="x", padx=6, pady=(0, 6))
        self.check_btn = ttk.Button(buttons, text="Conferir resposta", command=self.check)
        self.check_btn.pack(side="left")
        self.record_btn = ttk.Button(buttons, text="Gravar turno", command=self.record)
        self.record_btn.pack(side="left", padx=8)
        self.result = tk.StringVar(value="")
        ttk.Label(answer, textvariable=self.result, wraplength=900).pack(
            anchor="w", padx=6, pady=(0, 6)
        )

        ttk.Label(root, text="Turnos gravados nesta sessão", font=("Segoe UI", 11, "bold")).pack(
            anchor="w", padx=10
        )
        self.log_text = tk.Text(root, height=8, wrap="word", font=("Consolas", 9), state="disabled")
        self.log_text.pack(fill="both", expand=True, padx=10, pady=(0, 6))

        self.status = tk.StringVar(value="")
        ttk.Label(root, textvariable=self.status).pack(anchor="w", padx=10, pady=(0, 8))

        self.load_case()
        self.set_inputs_enabled(False)
        self.tick()

    # --- setup -----------------------------------------------------------------

    def load_case(self) -> None:
        try:
            self.case = load_case(self.case_path)
        except SessionError as exc:
            self.case = None
            self.status.set(f"Caso não carregado: {exc}")
            self.start_btn.config(state="disabled")
            return
        self.suspect.config(values=self.case.suspects)
        self.suspect.set(self.case.suspects[0])
        self.start_btn.config(state="normal")
        self.status.set(
            f"Caso seed {self.case.seed:05d} lido. Nada foi gravado. "
            "Aperte 'Iniciar sessão' para começar o relógio."
        )

    def set_inputs_enabled(self, enabled: bool) -> None:
        entry_state: Literal["normal", "disabled"] = "normal" if enabled else "disabled"
        self.minutes.config(state=entry_state)
        self.question.config(state=entry_state)
        self.answer.config(state=entry_state)
        self.suspect.config(state="readonly" if enabled else "disabled")
        self.kind.config(state="readonly" if enabled else "disabled")
        for button in (self.rule_btn, self.check_btn, self.record_btn):
            button.config(state=entry_state)

    # --- actions ---------------------------------------------------------------

    def start(self) -> None:
        if self.case is None or self.clock.started:
            return
        self.clock.start()
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.log = TurnLog(self.out_dir, self.case.seed, stamp)
        self.set_inputs_enabled(True)
        self.start_btn.config(state="disabled")
        self.status.set(f"Sessão iniciada. Turnos vão para {self.log.turns_path.name}.")

    def _parsed_inputs(self) -> tuple[str, int | None, str] | None:
        if self.case is None:
            return None
        who = self.suspect.get()
        if not who:
            self.status.set("Escolha o suspeito.")
            return None
        kind = self.kind_labels.get(self.kind.get(), KIND_PLACE_OR_TIME)
        if kind != KIND_PLACE_OR_TIME:
            return who, None, kind
        try:
            minutes = parse_minutes(self.minutes.get())
        except SessionError as exc:
            self.status.set(str(exc))
            return None
        return who, minutes, kind

    def show_rule(self) -> None:
        parsed = self._parsed_inputs()
        if parsed is None or self.case is None:
            return
        who, minutes, kind = parsed
        expectation = expected_for(self.case, who, minutes, kind)
        decision = expectation.decision
        lie = "mentira planejada" if decision.act["is_lie"] else "fala verdadeira ou desvio"
        self.rule_text.set(
            f"Ato: {decision.act['act']} ({lie}). {expectation.must_say()} "
            f"Fiscal: {expectation.verdict.decision}."
        )
        self.status.set("Regra mostrada. Nada foi gravado.")

    def check(self) -> None:
        parsed = self._parsed_inputs()
        if parsed is None or self.case is None:
            return
        if self.clock.expired():
            self.status.set("Tempo esgotado. Não é possível conferir mais respostas.")
            return
        who, minutes, kind = parsed
        try:
            expectation = expected_for(self.case, who, minutes, kind)
            issues = check_answer(self.case, expectation, self.answer.get("1.0", "end"))
        except SessionError as exc:
            self.result.set(str(exc))
            return
        if issues:
            self.result.set(f"Reprovada: {', '.join(issues)}.")
        else:
            self.result.set("Aprovada: a resposta pode ser dita.")

    def record(self) -> None:
        parsed = self._parsed_inputs()
        if parsed is None or self.case is None or self.log is None:
            return
        if self.clock.expired():
            self.status.set("Tempo esgotado. Nenhum turno novo é gravado.")
            return
        who, minutes, kind = parsed
        try:
            output = make_turn(
                self.case,
                self.turn_index,
                who,
                minutes,
                self.question.get(),
                self.answer.get("1.0", "end"),
                self.clock.elapsed(),
                kind=kind,
            )
        except SessionError as exc:
            self.status.set(str(exc))
            return
        self.log.append(output)
        self.turn_index += 1
        accepted = output.diagnostics["accepted"]
        self.result.set(
            "Gravado: aprovada."
            if accepted
            else f"Gravado: reprovada ({', '.join(output.diagnostics['final_issues'])})."
        )
        self._append_log_line(
            f"#{output.diagnostics['turn_index']} {who} {output.diagnostics['question_time'] or '-'} "
            f"[{kind}]: "
            f"{output.record['player_text']} -> {'OK' if accepted else 'REPROVADA'}"
        )
        self.question.delete(0, "end")
        self.answer.delete("1.0", "end")
        self.status.set(f"{self.turn_index} turno(s) gravado(s) nesta sessão.")

    def _append_log_line(self, line: str) -> None:
        self.log_text.config(state="normal")
        self.log_text.insert("end", line + "\n")
        self.log_text.config(state="disabled")

    # --- clock -----------------------------------------------------------------

    def tick(self) -> None:
        elapsed = self.clock.elapsed()
        self.elapsed_var.set(f"Decorrido: {clock_text(elapsed)}")
        self.remaining_var.set(f"Restante: {clock_text(self.clock.remaining())}")
        if self.clock.expired() and not self.locked:
            self.locked = True
            self.set_inputs_enabled(False)
            self.status.set("Tempo esgotado. Os turnos já gravados ficam no arquivo.")
        self.root.after(TICK_MS, self.tick)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Free-question training screen (SAMPLE).")
    parser.add_argument("--case", type=Path, default=DEFAULT_CASE)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--minutes", type=float, default=DEFAULT_SESSION_MINUTES)
    args = parser.parse_args(argv)
    root = tk.Tk()
    FreeQuestionWindow(root, args.case, args.out_dir, args.minutes)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
