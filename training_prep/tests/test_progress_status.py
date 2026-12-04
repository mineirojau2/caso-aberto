"""Tests for progress_status.py (stdlib only). Run from training_prep/: python3 -m unittest discover -s tests"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

import progress_status as ps  # noqa: E402


class ProgressTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_events_round_trip_and_partial_tail_is_ignored(self) -> None:
        log = ps.EventLog(self.dir / ps.PROGRESS_FILE)
        log.write({"type": "train", "step": 1, "loss": 2.0})
        log.write({"type": "train", "step": 2, "loss": 1.5})
        with (self.dir / ps.PROGRESS_FILE).open("a", encoding="utf-8") as fh:
            fh.write('{"type": "train", "st')
        events = ps.read_events(self.dir / ps.PROGRESS_FILE)
        self.assertEqual([e["step"] for e in events], [1, 2])

    def test_bad_line_in_the_middle_is_an_error(self) -> None:
        path = self.dir / ps.PROGRESS_FILE
        path.write_text('{"type": "train"\n{"type": "train", "step": 2}\n', encoding="utf-8")
        with self.assertRaises(ValueError):
            ps.read_events(path)

    def test_status_is_replaced_and_readable(self) -> None:
        ps.write_status(self.dir, state="running", step=3, total_steps=10)
        ps.write_status(self.dir, state="paused", step=3, total_steps=10)
        status = ps.read_status(self.dir)
        self.assertEqual(status["state"], "paused")
        self.assertFalse((self.dir / "status.json.tmp").exists())

    def test_control_files(self) -> None:
        self.assertIsNone(ps.control_requested(self.dir))
        (self.dir / ps.PAUSE_FILE).touch()
        self.assertEqual(ps.control_requested(self.dir), "pause")
        (self.dir / ps.STOP_FILE).touch()
        self.assertEqual(ps.control_requested(self.dir), "stop")

    def test_summary_numbers(self) -> None:
        events = [
            {"ts": 100.0, "type": "eval", "step": 0, "test_loss": 3.0, "elapsed_s": 0.0},
            {"ts": 110.0, "type": "train", "step": 1, "loss": 2.5, "gpu_mem_gb": 5.1},
            {"ts": 120.0, "type": "train", "step": 2, "loss": 2.0, "gpu_mem_gb": 5.2},
            {"ts": 130.0, "type": "train", "step": 3, "loss": 1.8, "gpu_mem_gb": 5.2},
            {"ts": 131.0, "type": "checkpoint", "path": "checkpoint_epoch_1"},
        ]
        s = ps.summarize(events, total_steps=10)
        self.assertEqual(s["step"], 3)
        self.assertEqual(s["percent"], 30.0)
        self.assertEqual(s["train_loss"], 1.8)
        self.assertEqual(s["test_loss"], 3.0)
        self.assertEqual(s["train_points"], [(1, 2.5), (2, 2.0), (3, 1.8)])
        self.assertAlmostEqual(s["steps_per_s"], 0.1)  # 2 steps in 20 s
        self.assertAlmostEqual(s["eta_s"], 70.0)  # 7 steps left at 0.1 steps/s
        self.assertEqual(s["gpu_mem_gb"], 5.2)
        self.assertEqual(s["last_checkpoint"], "checkpoint_epoch_1")

    def test_summary_without_events(self) -> None:
        s = ps.summarize([], total_steps=10)
        self.assertEqual(s["step"], 0)
        self.assertIsNone(s["eta_s"])
        self.assertIsNone(s["train_loss"])


class StepCountTests(unittest.TestCase):
    def test_total_steps_matches_batches_per_epoch(self) -> None:
        import distill_train as dt

        cfg = dt.TrainConfig(
            base_model="Qwen/Qwen2.5-0.5B-Instruct",
            base_revision="7ae557604adf67be50417f59c2c2f167def9a775",
            learning_rate=2e-5, epochs=2, batch_size=16, max_seq_len=1024, seed=1, dataset="x", val_fraction=0.05,
        )
        self.assertEqual(dt.total_steps_for(cfg, 10431), 2 * 652)  # 10431 / 16 -> 652 steps per epoch
        self.assertEqual(dt.total_steps_for(cfg, 10431, max_steps=5), 5)
        self.assertEqual(dt.chunks([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]])


if __name__ == "__main__":
    unittest.main()
