"""Tests for merge_batches.py. Run from training_prep/: python3 -m unittest discover -s tests"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

import merge_batches as mb  # noqa: E402


def pair(seed: int, speaker: str, *, accepted: bool = True, version: str = "0.14", teacher: str = "T", text: str = "Estava no hall.") -> dict:
    return {
        "pair_version": version,
        "pair_id": f"case{seed:05d}-{speaker}",
        "case_id": f"case{seed:05d}",
        "seed": seed,
        "speaker": speaker,
        "act": {"act": "reveal", "content": "x"},
        "messages": [{"role": "system", "content": "s"}, {"role": "user", "content": "q"}],
        "target": text if accepted else None,
        "accepted": accepted,
        "issues": [] if accepted else ["ROOM_MISMATCH: x"],
        "teacher": teacher,
    }


def write_jsonl(path: Path, records: list[dict], trailing_newline: bool = True) -> None:
    text = "\n".join(json.dumps(r, ensure_ascii=False) for r in records)
    path.write_text(text + ("\n" if trailing_newline else ""), encoding="utf-8")


class MergeTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_cli(self, *extra: str, inputs: list[Path] | None = None, out: str = "merged.jsonl") -> int:
        argv = list(extra) + [str(p) for p in (inputs or [])] + ["--out", str(self.dir / out), "--manifest", str(self.dir / "manifest.json")]
        return mb.main(argv)

    def read_out(self, out: str = "merged.jsonl") -> list[dict]:
        return [json.loads(line) for line in (self.dir / out).read_text(encoding="utf-8").splitlines()]

    def test_one_pair_per_seed_speaker_keeps_first_and_reports_drop(self) -> None:
        a = self.dir / "batch_a.jsonl"
        b = self.dir / "batch_b.jsonl"
        write_jsonl(a, [pair(1, "tito"), pair(1, "ana"), pair(2, "tito")])
        write_jsonl(b, [pair(1, "tito"), pair(3, "tito", text="outra fala")])
        self.assertEqual(self.run_cli(inputs=[a, b]), 0)
        rows = self.read_out()
        self.assertEqual([(r["seed"], r["speaker"]) for r in rows], [(1, "tito"), (1, "ana"), (2, "tito"), (3, "tito")])
        manifest = json.loads((self.dir / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["totals"]["duplicates_dropped"], 1)
        dup = manifest["duplicates_dropped"][0]
        self.assertEqual(dup["kept"], {"source_file": "batch_a.jsonl", "source_line": 1})
        self.assertEqual(dup["dropped"], {"source_file": "batch_b.jsonl", "source_line": 1})
        self.assertTrue(dup["identical_content"])

    def test_same_seed_different_speakers_is_not_a_duplicate(self) -> None:
        a = self.dir / "batch_a.jsonl"
        write_jsonl(a, [pair(7, "a"), pair(7, "b"), pair(7, "c"), pair(7, "d")])
        self.assertEqual(self.run_cli(inputs=[a]), 0)
        self.assertEqual(len(self.read_out()), 4)
        manifest = json.loads((self.dir / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["unique_seeds"], 1)
        self.assertEqual(manifest["duplicates_dropped"], [])

    def test_provenance_is_added_and_original_fields_unchanged(self) -> None:
        a = self.dir / "batch_a.jsonl"
        original = pair(5, "tito", teacher="Qwen-Q6_K")
        write_jsonl(a, [original])
        (self.dir / "batch_a.stats.json").write_text(json.dumps({"marker": "SYNTHETIC", "pass_rate": 1.0}), encoding="utf-8")
        self.assertEqual(self.run_cli(inputs=[a]), 0)
        row = self.read_out()[0]
        prov = row.pop("provenance")
        self.assertEqual(row, original)
        self.assertEqual(prov["source_file"], "batch_a.jsonl")
        self.assertEqual(prov["source_line"], 1)
        self.assertEqual(prov["source_sha256"], mb.sha256_file(a))
        self.assertEqual(prov["pair_version"], "0.14")
        self.assertEqual(prov["teacher"], "Qwen-Q6_K")
        self.assertEqual(prov["stats"]["marker"], "SYNTHETIC")

    def test_no_stats_file_means_no_stats_provenance(self) -> None:
        a = self.dir / "batch_a.jsonl"
        write_jsonl(a, [pair(5, "tito")])
        self.assertEqual(self.run_cli(inputs=[a]), 0)
        self.assertNotIn("stats", self.read_out()[0]["provenance"])

    def test_partial_last_line_stops_unless_skipped(self) -> None:
        a = self.dir / "batch_a.jsonl"
        text = json.dumps(pair(1, "tito")) + "\n" + '{"pair_id": "case00002-tito", "seed": 2'
        a.write_text(text, encoding="utf-8")
        self.assertEqual(self.run_cli(inputs=[a]), 2)
        self.assertEqual(self.run_cli("--skip-partial-tail", inputs=[a]), 0)
        self.assertEqual(len(self.read_out()), 1)
        manifest = json.loads((self.dir / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["totals"]["partial_tail_skipped"], 1)

    def test_bad_line_in_the_middle_always_stops(self) -> None:
        a = self.dir / "batch_a.jsonl"
        a.write_text(json.dumps(pair(1, "tito")) + "\nnot json\n" + json.dumps(pair(2, "tito")) + "\n", encoding="utf-8")
        self.assertEqual(self.run_cli("--skip-partial-tail", inputs=[a]), 2)

    def test_missing_field_stops(self) -> None:
        a = self.dir / "batch_a.jsonl"
        bad = pair(1, "tito")
        del bad["teacher"]
        write_jsonl(a, [bad])
        self.assertEqual(self.run_cli(inputs=[a]), 2)

    def test_accepted_without_target_stops(self) -> None:
        a = self.dir / "batch_a.jsonl"
        bad = pair(1, "tito")
        bad["target"] = None
        write_jsonl(a, [bad])
        self.assertEqual(self.run_cli(inputs=[a]), 2)

    def test_accepted_only_and_sft_output(self) -> None:
        a = self.dir / "batch_a.jsonl"
        write_jsonl(a, [pair(1, "tito", accepted=False), pair(2, "tito"), pair(3, "tito", accepted=False)])
        self.assertEqual(self.run_cli("--accepted-only", "--sft-out", str(self.dir / "sft.jsonl"), inputs=[a]), 0)
        rows = self.read_out()
        self.assertEqual([r["seed"] for r in rows], [2])
        sft = [json.loads(line) for line in (self.dir / "sft.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(sft), 1)
        self.assertEqual(sft[0]["messages"][-1], {"role": "assistant", "content": "Estava no hall."})
        self.assertEqual(sft[0]["sft_version"], "0.1")

    def test_rejected_pair_still_blocks_its_key_without_accepted_only(self) -> None:
        a = self.dir / "batch_a.jsonl"
        b = self.dir / "batch_b.jsonl"
        write_jsonl(a, [pair(1, "tito", accepted=False)])
        write_jsonl(b, [pair(1, "tito")])
        self.assertEqual(self.run_cli(inputs=[a, b]), 0)
        self.assertEqual(len(self.read_out()), 1)
        self.assertFalse(self.read_out()[0]["accepted"])

    def test_require_single_version(self) -> None:
        a = self.dir / "batch_a.jsonl"
        b = self.dir / "batch_b.jsonl"
        write_jsonl(a, [pair(1, "tito", version="0.13")])
        write_jsonl(b, [pair(2, "tito", version="0.14")])
        self.assertEqual(self.run_cli("--require-single-version", inputs=[a, b]), 2)
        self.assertEqual(self.run_cli(inputs=[a, b]), 0)
        manifest = json.loads((self.dir / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["written_pair_versions"], ["0.13", "0.14"])

    def test_refuses_to_overwrite_without_flag(self) -> None:
        a = self.dir / "batch_a.jsonl"
        write_jsonl(a, [pair(1, "tito")])
        self.assertEqual(self.run_cli(inputs=[a]), 0)
        self.assertEqual(self.run_cli(inputs=[a]), 2)
        self.assertEqual(self.run_cli("--overwrite", inputs=[a]), 0)

    def test_output_is_deterministic(self) -> None:
        a = self.dir / "batch_a.jsonl"
        b = self.dir / "batch_b.jsonl"
        write_jsonl(a, [pair(1, "tito"), pair(2, "ana", accepted=False)])
        write_jsonl(b, [pair(2, "ana"), pair(4, "tito")])
        self.assertEqual(self.run_cli(inputs=[a, b], out="one.jsonl"), 0)
        self.assertEqual(self.run_cli("--overwrite", inputs=[a, b], out="two.jsonl"), 0)
        self.assertEqual((self.dir / "one.jsonl").read_bytes(), (self.dir / "two.jsonl").read_bytes())


    def test_test_split_is_by_seed_and_disjoint(self) -> None:
        a = self.dir / "batch_a.jsonl"
        write_jsonl(a, [pair(s, sp) for s in range(1, 301) for sp in ("tito", "ana")])
        self.assertEqual(self.run_cli("--test-fraction", "0.05", "--test-out", str(self.dir / "test.jsonl"), "--sft-out", str(self.dir / "sft.jsonl"), inputs=[a]), 0)
        train = self.read_out()
        test = [json.loads(line) for line in (self.dir / "test.jsonl").read_text(encoding="utf-8").splitlines()]
        train_seeds = {r["seed"] for r in train}
        test_seeds = {r["seed"] for r in test}
        self.assertTrue(test_seeds)
        self.assertEqual(train_seeds & test_seeds, set())
        self.assertEqual(len(train) + len(test), 600)
        self.assertLess(len(test_seeds), 40)
        sft_seeds = {json.loads(l)["pair_id"].split("-")[0] for l in (self.dir / "sft.jsonl").read_text(encoding="utf-8").splitlines()}
        self.assertFalse({f"case{s:05d}" for s in test_seeds} & sft_seeds)
        manifest = json.loads((self.dir / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["split"]["test_pairs"], len(test))

    def test_no_test_split_by_default(self) -> None:
        a = self.dir / "batch_a.jsonl"
        write_jsonl(a, [pair(s, "tito") for s in range(1, 50)])
        self.assertEqual(self.run_cli(inputs=[a]), 0)
        self.assertEqual(len(self.read_out()), 49)

    def test_output_is_not_an_input(self) -> None:
        a = self.dir / "batch_a.jsonl"
        write_jsonl(a, [pair(1, "tito")])
        self.assertEqual(self.run_cli("--overwrite", inputs=[a], out="batch_a.jsonl"), 2)


if __name__ == "__main__":
    unittest.main()
