"""Tests for the helpers of gpu_batch_screen.py (no GUI, no GPU, standard library only)."""

import json
import tempfile
import unittest
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import gpu_batch_screen as g  # noqa: E402


class FolderStateTest(unittest.TestCase):
    def test_missing_empty_and_not_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(g.folder_state(root / "novo"), "missing")
            self.assertEqual(g.folder_state(root), "empty")
            (root / "x.txt").write_text("a", encoding="utf-8")
            self.assertEqual(g.folder_state(root), "not_empty")


class CountTest(unittest.TestCase):
    def test_counts_accepted_and_rejected_and_skips_partial_tail(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            lines = [json.dumps({"accepted": True}), json.dumps({"accepted": False}), json.dumps({"accepted": True})]
            (folder / "batch_001_seeds00000_x.jsonl").write_text("\n".join(lines) + "\n{\"accepted\": tru", encoding="utf-8")
            summary = g.folder_summary(folder)
            self.assertEqual(summary, {"files": 1, "pairs": 3, "accepted": 2, "rejected": 1})


class CommandTest(unittest.TestCase):
    def test_command_uses_generator_flags_and_training_cwd(self):
        config = {"batch_size": 1000}
        args, cwd = g.build_command("python", Path("C:/x/training"), config, 3055)
        self.assertEqual(args[:3], ["python", "-m", g.GENERATOR_MODULE])
        self.assertIn("gguf-q6k", args)
        self.assertEqual(args[args.index("--batch-size") + 1], "1000")
        self.assertEqual(args[args.index("--start-seed") + 1], "3055")
        self.assertIn("--no-gui", args)
        self.assertEqual(cwd, Path("C:/x/training"))


class CopyAndNewOutputsTest(unittest.TestCase):
    def test_new_outputs_ignores_files_seen_before(self):
        with tempfile.TemporaryDirectory() as tmp:
            runs = Path(tmp)
            (runs / "batch_001_old.jsonl").write_text("", encoding="utf-8")
            before = {p.name for p in runs.iterdir()}
            (runs / "batch_002_new.jsonl").write_text("{}\n", encoding="utf-8")
            (runs / "batch_002_new.stats.json").write_text("{}", encoding="utf-8")
            (runs / "other.txt").write_text("", encoding="utf-8")
            names = [p.name for p in g.new_outputs(runs, before)]
            self.assertEqual(names, ["batch_002_new.jsonl", "batch_002_new.stats.json"])

    def test_copy_verified_copies_and_checks_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = Path(tmp) / "runs"
            src_dir.mkdir()
            src = src_dir / "batch_003.jsonl"
            src.write_text("{\"a\": 1}\n", encoding="utf-8")
            out = Path(tmp) / "lote"
            self.assertEqual(g.copy_verified([src], out), ["batch_003.jsonl"])
            self.assertEqual((out / "batch_003.jsonl").read_bytes(), src.read_bytes())


class SeedTest(unittest.TestCase):
    def test_next_seed_from_stats_takes_the_largest(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "a.stats.json").write_text(json.dumps({"next_seed": 1000}), encoding="utf-8")
            (folder / "b.stats.json").write_text(json.dumps({"next_seed": 3055}), encoding="utf-8")
            self.assertEqual(g.next_seed_from_stats(folder), 3055)
            self.assertIsNone(g.next_seed_from_stats(Path(tmp) / "nada"))


class ConfigTest(unittest.TestCase):
    def test_shipped_config_loads(self):
        cfg = g.load_config(g.DEFAULT_CONFIG)
        self.assertEqual(cfg["pair_version"], "0.14")
        self.assertEqual(cfg["batch_size"], 1000)


class LiveProgressTest(unittest.TestCase):
    def test_new_batch_file_is_the_first_unseen_batch_jsonl(self):
        with tempfile.TemporaryDirectory() as tmp:
            runs = Path(tmp)
            (runs / "batch_001_old.jsonl").write_text("", encoding="utf-8")
            before = {p.name for p in runs.iterdir()}
            self.assertIsNone(g.new_batch_file(runs, before))
            (runs / "batch_002_new.jsonl").write_text("{}\n", encoding="utf-8")
            (runs / "batch_002_new.stats.json").write_text("{}", encoding="utf-8")
            self.assertEqual(g.new_batch_file(runs, before).name, "batch_002_new.jsonl")

    def test_format_counts_shows_all_four_numbers(self):
        text = g.format_counts({"files": 2, "pairs": 10, "accepted": 7, "rejected": 3})
        self.assertIn("Aceitos: 7", text)
        self.assertIn("Rejeitados: 3", text)
        self.assertIn("Pares: 10", text)
        self.assertIn("Arquivos: 2", text)


if __name__ == "__main__":
    unittest.main()
