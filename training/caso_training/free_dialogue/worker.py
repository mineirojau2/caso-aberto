"""Background training run: the work happens off the window's thread and reports through a queue.

The window never generates text itself. It starts a ``TrainingWorker``, then drains the queue on a
timer. Messages are ``(kind, payload)`` tuples:

- ``("status", text)``: what is happening now;
- ``("loaded", model_name)``: the model that answers, once it is loaded;
- ``("started", turns_path)``: where the turns are written, as a full path;
- ``("lines", [str, ...])``: one block per recorded turn;
- ``("counts", text)``: running totals;
- ``("done", text)``: the run ended (reached the target, time, stop, or an error).
"""

from __future__ import annotations

import queue
import threading
import time
from collections.abc import Callable
from pathlib import Path

from caso_training.dialogue.boca import Generator
from caso_training.free_dialogue.auto import AutoRun
from caso_training.free_dialogue.session import CaseFile, SessionClock

IDLE_SLEEP_S = 0.05
Message = tuple[str, object]


class TrainingWorker(threading.Thread):
    """Runs the question bank for ``target`` turns or until the clock ends, whichever is first."""

    def __init__(
        self,
        case: CaseFile,
        out_dir: Path,
        stamp: str,
        target: int,
        clock: SessionClock,
        probe_every: int,
        turns_per_minute: float,
        messages: queue.Queue[Message],
        stop: threading.Event,
        load_model: Callable[[], Generator] | None = None,
    ) -> None:
        super().__init__(daemon=True)
        self.case = case
        self.out_dir = out_dir
        self.stamp = stamp
        self.target = target
        self.clock = clock
        self.probe_every = probe_every
        self.turns_per_minute = turns_per_minute
        self.messages = messages
        self.stop_event = stop
        self.load_model = load_model
        self.summary: dict[str, object] = {}

    def run(self) -> None:
        try:
            self._run()
        except Exception as exc:  # any failure is reported to the window, never lost
            self.messages.put(("done", f"Erro no treino: {exc}"))

    def _run(self) -> None:
        generator: Generator | None = None
        if self.load_model is not None:
            self.messages.put(("status", "Carregando o modelo... isso pode demorar."))
            try:
                generator = self.load_model()
            except Exception as exc:  # shown to the person; the run does not start silently
                self.messages.put(("done", f"Modelo indisponível, treino não iniciado: {exc}"))
                return
            self.messages.put(("loaded", generator.name))
        run = AutoRun(
            self.case,
            self.out_dir,
            self.stamp,
            self.probe_every,
            self.turns_per_minute,
            generator,
        )
        self.messages.put(("started", str(run.log.turns_path)))
        self.messages.put(("status", f"Treino iniciado: até {self.target} perguntas."))
        while not self.stop_event.is_set() and run.turn_index < self.target:
            if self.clock.expired():
                break
            before = run.turn_index
            run.run_chunk(self.clock.elapsed(), stop_at=self.target)
            lines = run.drain_lines()
            if lines:
                self.messages.put(("lines", lines))
            if run.turn_index != before:
                self.messages.put(("counts", _counts_text(run)))
            else:
                time.sleep(IDLE_SLEEP_S)
        self.summary = run.summary()
        if self.stop_event.is_set():
            reason = "Treino parado"
        elif run.turn_index >= self.target:
            reason = "Pronto"
        else:
            reason = "Tempo esgotado"
        self.messages.put(
            (
                "done",
                f"{reason}: {run.turn_index} perguntas gravadas. "
                f"Arquivos em: {run.log.turns_path.parent}",
            )
        )


def _counts_text(run: AutoRun) -> str:
    return (
        f"Turnos: {run.turn_index} · aprovados: {run.accepted} · reprovados: {run.rejected} · "
        f"sondas com erro de propósito: {run.probes} · resposta: {run.answer_source}"
    )
