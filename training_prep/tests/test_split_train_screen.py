"""Tests for the helpers of split_train_screen.py (no GUI, no GPU, no training; standard library only)."""

import json
import tempfile
import unittest
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import split_train_screen as s  # noqa: E402


def pair(case_id, pair_id, target="Estava no quarto 2 às 19:30."):
    return {
        "pair_version": "0.14", "pair_id": pair_id, "case_id": case_id, "seed": int(case_id[4:]),
        "speaker": "tito", "accepted": True, "target": target, "teacher": "t",
        "messages": [
            {"role": "system", "content": "Você é Tito."},
            {"role": "user", "content": "Onde você estava?"},
        ],
    }


def screen_config():
    return {
        "train": {k: 1 for k in s.TRAIN_FIELDS},
        "run": {"micro_batch": 1, "optimizer": "adamw8bit", "grad_checkpointing": True},
        "teacher": "t", "teacher_approval": "aprovado", "pair_version": "0.14",
    }


class ConfigTest(unittest.TestCase):
    def test_real_config_loads(self):
        cfg = s.load_screen_config(s.DEFAULT_CONFIG)
        self.assertEqual(set(cfg["train"]), set(s.TRAIN_FIELDS))
        self.assertEqual(len(cfg["train"]["base_revision"]), 40)

    def test_rejects_extra_train_field(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.json"
            cfg = screen_config()
            cfg["train"]["extra"] = 1
            path.write_text(json.dumps(cfg), encoding="utf-8")
            with self.assertRaises(s.ScreenError):
                s.load_screen_config(path)


class RecordTest(unittest.TestCase):
    def test_sft_record_puts_teacher_line_last(self):
        rec = s.sft_record(pair("case00001", "case00001-00"))
        self.assertEqual(rec["messages"][-1], {"role": "assistant", "content": "Estava no quarto 2 às 19:30."})
        self.assertEqual([m["role"] for m in rec["messages"]], ["system", "user", "assistant"])
        self.assertEqual(rec["sft_version"], "0.1")

    def test_read_pairs_refuses_rejected_pair(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.jsonl"
            bad = pair("case00001", "case00001-00")
            bad["accepted"] = False
            path.write_text(json.dumps(bad) + "\n", encoding="utf-8")
            with self.assertRaises(s.ScreenError):
                s.read_pairs(path)


class CheckSplitTest(unittest.TestCase):
    def _write(self, folder, name, pairs):
        path = folder / name
        path.write_text("".join(json.dumps(p) + "\n" for p in pairs), encoding="utf-8")
        return path

    def test_matching_files_pass_and_overlap_is_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            tr = self._write(d, "t.jsonl", [pair("case00001", "case00001-00"), pair("case00002", "case00002-00")])
            va = self._write(d, "v.jsonl", [pair("case00003", "case00003-00")])
            stats = {
                "train": {"sha256": s.sha256_file(tr), "rows": 2, "cases": 2},
                "validation": {"sha256": s.sha256_file(va), "rows": 1, "cases": 1},
            }
            errors, train, val = s.check_split(tr, va, stats)
            self.assertEqual(errors, [])
            self.assertEqual((len(train), len(val)), (2, 1))
            stats["train"]["sha256"] = "0" * 64
            errors, _, _ = s.check_split(tr, va, stats)
            self.assertTrue(any("sha256" in e for e in errors))

    def test_case_on_both_sides_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            tr = self._write(d, "t.jsonl", [pair("case00001", "case00001-00")])
            va = self._write(d, "v.jsonl", [pair("case00001", "case00001-01")])
            stats = {"train": {"sha256": s.sha256_file(tr), "rows": 1, "cases": 1},
                     "validation": {"sha256": s.sha256_file(va), "rows": 1, "cases": 1}}
            errors, _, _ = s.check_split(tr, va, stats)
            self.assertIn("a case is on both sides of the split", errors)


class RunFolderTest(unittest.TestCase):
    def test_marker_and_new_folder_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertIsNotNone(s.run_folder_problem(root / "run_sem_marca"))
            self.assertIsNone(s.run_folder_problem(root / "SYNTHETIC_novo"))
            (root / "SYNTHETIC_usada").mkdir()
            (root / "SYNTHETIC_usada" / "x.txt").write_text("a", encoding="utf-8")
            self.assertIsNotNone(s.run_folder_problem(root / "SYNTHETIC_usada"))


class PrepareRunTest(unittest.TestCase):
    def test_prepare_writes_manifest_with_checked_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            tr = d / "t.jsonl"
            va = d / "v.jsonl"
            tr.write_text(json.dumps(pair("case00001", "case00001-00")) + "\n", encoding="utf-8")
            va.write_text(json.dumps(pair("case00002", "case00002-00")) + "\n", encoding="utf-8")
            cfg = screen_config()
            cfg["train"]["val_fraction"] = 0.1
            out = d / "SYNTHETIC_teste"
            paths = s.prepare_run(out, cfg, tr, va, [pair("case00001", "case00001-00")],
                                  [pair("case00002", "case00002-00")], lambda _t: None)
            manifest = json.loads(paths["manifest"].read_text(encoding="utf-8"))
            self.assertEqual(manifest["options"]["test_fraction"], 0.1)
            self.assertTrue(manifest["options"]["accepted_only"])
            self.assertEqual(manifest["written_pair_versions"], ["0.14"])
            self.assertEqual(manifest["sft"]["sha256"], s.sha256_file(paths["sft"]))
            self.assertEqual(manifest["test"]["records"], 1)
            self.assertEqual(manifest["sources"][0]["partial_tail_skipped"], False)
            cmd = s.distill_command("python", out, paths, cfg, "ref")
            self.assertIn("--execute", cmd)
            self.assertIn("--grad-checkpointing", cmd)


class ProgressTest(unittest.TestCase):
    def test_reads_latest_step_and_skips_partial_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "plan.json").write_text(json.dumps({"counts": {"steps_planned": 100}}), encoding="utf-8")
            (d / "progress.jsonl").write_text(
                json.dumps({"type": "train", "step": 3, "epoch": 1, "loss": 1.5, "elapsed_s": 9.0}) + "\n"
                + json.dumps({"type": "eval", "test_loss": 1.2}) + "\n"
                + '{"type": "train", "st', encoding="utf-8")
            info = s.read_progress(d)
            self.assertEqual((info["step"], info["planned"], info["test_loss"]), (3, 100, 1.2))
            self.assertAlmostEqual(s.progress_fraction(info), 0.03)

    def test_elapsed_format(self):
        self.assertEqual(s.format_elapsed(3725.9), "01:02:05")


if __name__ == "__main__":
    unittest.main()
