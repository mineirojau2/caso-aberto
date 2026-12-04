"""Tests for distill_train.py and make_dataset_card.py. Standard library only, no torch.

Run from training_prep/: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

import distill_train as dt  # noqa: E402
import make_dataset_card as card  # noqa: E402
import merge_batches as mb  # noqa: E402

REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"


def config_dict(**over: object) -> dict:
    base = {
        "base_model": "Qwen/Qwen2.5-0.5B-Instruct",
        "base_revision": REVISION,
        "learning_rate": 0.00002,
        "epochs": 2,
        "batch_size": 16,
        "max_seq_len": 512,
        "seed": 20261203,
        "dataset": "merged_sft.jsonl",
        "val_fraction": 0.05,
    }
    base.update(over)
    return base


def pair(seed: int, speaker: str, *, accepted: bool = True, issues: list | None = None) -> dict:
    return {
        "pair_version": "0.14",
        "pair_id": f"case{seed:05d}-{speaker}",
        "case_id": f"case{seed:05d}",
        "seed": seed,
        "speaker": speaker,
        "act": {"act": "reveal", "content": "x"},
        "messages": [{"role": "system", "content": "s"}, {"role": "user", "content": "q"}],
        "target": "Estava no hall." if accepted else None,
        "accepted": accepted,
        "issues": issues or ([] if accepted else ["ROOM_MISMATCH: x"]),
        "teacher": "T",
    }


def write_jsonl(path: Path, rows: list[dict], *, partial_tail: bool = False) -> None:
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    if partial_tail:
        text += '{"pair_id": "cut'
    path.write_text(text, encoding="utf-8")


class FakeTokenizer:
    eos_token_id = 0
    pad_token_id = None

    def apply_chat_template(self, messages, tokenize=False, add_generation_prompt=True):
        text = "".join(f"<{m['role']}>{m['content']}" for m in messages)
        return text + ("<assistant>" if add_generation_prompt else "")

    def encode(self, text, add_special_tokens=False):
        return [ord(c) for c in text]


class PlanTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.batch = self.dir / "batch_a.jsonl"
        rows = [pair(s, sp, accepted=(s % 4 != 0)) for s in range(1, 41) for sp in ("a", "b")]
        write_jsonl(self.batch, rows)
        self.config = self.dir / "config.json"
        self.config.write_text(json.dumps(config_dict()), encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def merge(self, *extra: str) -> None:
        argv = [str(self.batch), "--out", str(self.dir / "merged.jsonl"), "--manifest", str(self.dir / "m.json"),
                "--accepted-only", "--sft-out", str(self.dir / "sft.jsonl"), "--test-out", str(self.dir / "test.jsonl"),
                "--test-fraction", "0.05", "--require-single-version", "--teacher-approval", "founder-test-ref", *extra]
        self.assertEqual(mb.main(argv), 0)

    def args(self, **over: object) -> argparse.Namespace:
        base = dict(config=self.config, sft=self.dir / "sft.jsonl", manifest=self.dir / "m.json",
                    test=self.dir / "test.jsonl", out_dir=self.dir / "run_SYNTHETIC_x", execute=False, approval_ref="")
        base.update(over)
        return argparse.Namespace(**base)

    def test_config_rules(self) -> None:
        self.assertEqual(dt.TrainConfig(**config_dict()).validate(), [])
        bad = dt.TrainConfig(**config_dict(base_model="other/model", base_revision="short"))
        self.assertEqual(len(bad.validate()), 2)

    def test_config_rejects_unknown_keys(self) -> None:
        raw = config_dict(extra=1)
        self.config.write_text(json.dumps(raw), encoding="utf-8")
        with self.assertRaises(dt.PlanError):
            dt.load_config(self.config)

    def test_plan_is_clean_and_trains_nothing(self) -> None:
        self.merge()
        self.assertEqual(dt.run(self.args()), 0)
        plan = json.loads((self.dir / "run_SYNTHETIC_x" / "plan.json").read_text(encoding="utf-8"))
        self.assertEqual(plan["marker"], "PLAN_ONLY")
        self.assertEqual(plan["errors"], [])
        self.assertTrue(plan["ready_to_execute"])
        self.assertFalse((self.dir / "run_SYNTHETIC_x" / "run.json").exists())

    def test_tampered_sft_is_refused(self) -> None:
        self.merge()
        with (self.dir / "sft.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"sft_version": "0.1", "pair_id": "x", "messages": [{"role": "user", "content": "q"}, {"role": "assistant", "content": "y"}]}) + "\n")
        self.assertEqual(dt.run(self.args()), 2)

    def test_partial_batch_is_flagged(self) -> None:
        write_jsonl(self.batch, [pair(1, "a"), pair(2, "a")], partial_tail=True)
        self.merge("--skip-partial-tail")
        self.assertEqual(dt.run(self.args()), 2)
        plan = json.loads((self.dir / "run_SYNTHETIC_x" / "plan.json").read_text(encoding="utf-8"))
        self.assertTrue(any("still being written" in e for e in plan["errors"]))

    def test_execute_needs_approval_and_marker(self) -> None:
        self.merge()
        with self.assertRaises(dt.PlanError):
            dt.run(self.args(execute=True, approval_ref=""))
        with self.assertRaises(dt.PlanError):
            dt.run(self.args(execute=True, approval_ref="ok", out_dir=self.dir / "run_plain"))

    def test_config_test_fraction_must_match_manifest(self) -> None:
        self.merge()
        self.config.write_text(json.dumps(config_dict(val_fraction=0.1)), encoding="utf-8")
        self.assertEqual(dt.run(self.args()), 2)


class LoopMathTests(unittest.TestCase):
    def test_prompt_is_masked_and_target_ends_with_eos(self) -> None:
        msgs = [{"role": "user", "content": "ab"}, {"role": "assistant", "content": "cd"}]
        ids, labels = dt.encode_example(FakeTokenizer(), msgs, 512)
        n_prompt = len(FakeTokenizer().apply_chat_template(msgs[:-1]))
        self.assertTrue(all(x == dt.IGNORE_INDEX for x in labels[:n_prompt]))
        self.assertEqual(labels[n_prompt:], ids[n_prompt:])
        self.assertEqual(ids[-1], 0)

    def test_too_long_is_dropped_and_counted(self) -> None:
        msgs = [{"role": "user", "content": "q"}, {"role": "assistant", "content": "x" * 50}]
        examples, too_long = dt.encode_dataset(FakeTokenizer(), [{"messages": msgs}, {"messages": msgs[:1] + [{"role": "assistant", "content": "y"}]}], 40)
        self.assertEqual(too_long, 1)
        self.assertEqual(len(examples), 1)

    def test_batches_cover_every_index_once_and_are_deterministic(self) -> None:
        a = dt.iterate_batches(37, 8, 20261203, 0)
        self.assertEqual(sorted(i for b in a for i in b), list(range(37)))
        self.assertEqual(a, dt.iterate_batches(37, 8, 20261203, 0))
        self.assertNotEqual(a, dt.iterate_batches(37, 8, 20261203, 1))

    def test_collate_pads_and_masks(self) -> None:
        batch = dt.collate([([1, 2, 3], [-100, 2, 3]), ([4], [4])], pad_id=9)
        self.assertEqual(batch["input_ids"], [[1, 2, 3], [4, 9, 9]])
        self.assertEqual(batch["labels"], [[-100, 2, 3], [4, -100, -100]])
        self.assertEqual(batch["attention_mask"], [[1, 1, 1], [1, 0, 0]])


class CardTests(unittest.TestCase):
    def test_card_reports_manifest_numbers_and_is_synthetic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            rows = [pair(s, "a", accepted=(s % 2 == 0), issues=[] if s % 2 == 0 else ["ROOM_MISMATCH: x"]) for s in range(1, 21)]
            write_jsonl(d / "b.jsonl", rows)
            self.assertEqual(mb.main([str(d / "b.jsonl"), "--out", str(d / "m.jsonl"), "--manifest", str(d / "m.json"),
                                      "--accepted-only", "--sft-out", str(d / "sft.jsonl"), "--test-out", str(d / "t.jsonl"),
                                      "--test-fraction", "0.05"]), 0)
            manifest = json.loads((d / "m.json").read_text(encoding="utf-8"))
            args = argparse.Namespace(name="sft_v0", manifest_sha="0" * 64, teacher_approval="none recorded",
                                      pipeline_commit="abc1234", generation_seed="7", human_review="pending")
            text = card.render(manifest, args, card.issue_codes([d / "b.jsonl"]))
            self.assertIn("Marker: `SYNTHETIC`", text)
            self.assertIn("ROOM_MISMATCH: 10", text)
            self.assertIn(f"| Unique pairs written | {manifest['totals']['written']} |", text)
            self.assertIn("Teacher approval: none recorded", text)
            self.assertNotIn(str(d), text)


if __name__ == "__main__":
    unittest.main()
