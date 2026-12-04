"""Tests for the background training worker: it runs without the window and reports via a queue."""

from __future__ import annotations

import queue
import threading
from pathlib import Path

from caso_training.dialogue.boca import ScriptedGenerator
from caso_training.free_dialogue.auto import AUTO_MARKER
from caso_training.free_dialogue.generated import generate_case
from caso_training.free_dialogue.session import SessionClock
from caso_training.free_dialogue.worker import TrainingWorker


def _run(tmp_path: Path, target: int, load=None, stop_first: bool = False):
    messages: queue.Queue = queue.Queue()
    stop = threading.Event()
    if stop_first:
        stop.set()
    clock = SessionClock(3600.0)
    clock.start()
    worker = TrainingWorker(
        generate_case(1).case,
        tmp_path,
        "t-worker",
        target,
        clock,
        probe_every=4,
        turns_per_minute=1e9,
        messages=messages,
        stop=stop,
        load_model=load,
    )
    worker.start()
    worker.join(timeout=60)
    assert not worker.is_alive()
    items = []
    while not messages.empty():
        items.append(messages.get())
    return worker, items


def _done(items) -> str:
    return [payload for kind, payload in items if kind == "done"][-1]


def test_worker_reaches_the_target_and_reports_paths(tmp_path):
    worker, items = _run(tmp_path, target=30)
    assert worker.summary["turns"] == 30
    assert "Pronto: 30 perguntas gravadas" in _done(items)
    started = [p for kind, p in items if kind == "started"]
    assert started and started[0].endswith(".turns.jsonl")
    assert AUTO_MARKER in started[0]
    assert any(kind == "lines" for kind, _ in items)


def test_worker_stops_when_asked(tmp_path):
    _, items = _run(tmp_path, target=30, stop_first=True)
    assert "Treino parado" in _done(items)


def test_worker_reports_a_model_that_fails_to_load(tmp_path):
    def broken():
        raise OSError("checkpoint not found")

    _, items = _run(tmp_path, target=10, load=broken)
    assert "Modelo indisponível" in _done(items)
    assert not any(kind == "started" for kind, _ in items)


def test_worker_reports_the_loaded_model_and_uses_it(tmp_path):
    generator = ScriptedGenerator(["Estou aqui, sem nada a dizer."])
    worker, items = _run(tmp_path, target=20, load=lambda: generator)
    loaded = [name for kind, name in items if kind == "loaded"]
    assert loaded == [generator.name]
    assert worker.summary["answer_source"] == "model"
    assert worker.summary["turns"] == 20
