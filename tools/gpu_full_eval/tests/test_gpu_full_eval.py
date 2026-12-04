"""Tests for the gpu_full sample run. No model, no torch, no GUI: they use synthetic pairs."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "boca_v0_eval"))

import gpu_full_eval as g  # noqa: E402


def make_pair(reply: str = "Estava na cozinha às 20:10.") -> dict:
    """A SYNTHETIC validation_chat record: system, user, reference reply."""
    return {
        "pair_id": "case1-0001",
        "messages": [
            {"role": "system", "content": "Você é Lia, motorista na Pensão Santa Clara. Estamos na Pensão Santa Clara, em 1962."},
            {"role": "user", "content": "Pergunta do detetive: Onde você estava às 20:10?"},
            {"role": "assistant", "content": reply},
        ],
    }


class PromptTest(unittest.TestCase):
    def test_sft_prompt_drops_reference_reply(self) -> None:
        msgs = g.sft_messages(make_pair())
        self.assertEqual([m["role"] for m in msgs], ["system", "user"])
        self.assertNotIn("cozinha", " ".join(m["content"] for m in msgs[1:]))

    def test_reference_must_be_last(self) -> None:
        rec = make_pair()
        rec["messages"] = rec["messages"][:-1]
        with self.assertRaises(ValueError):
            g.sft_messages(rec)


class ChecksTest(unittest.TestCase):
    def test_checks_use_the_shared_core_keys(self) -> None:
        import boca_v0_eval as core

        rec = make_pair("Estava na cozinha às 20:10.")
        row = {"reply": "Estava na cozinha às 20:10.", "hit_max_tokens": False}
        res = core.checks(row, rec, core.venues_of([rec]))
        for k in core.CHECK_KEYS:
            self.assertIn(k, res)
        self.assertFalse(res["empty"])
        self.assertFalse(res["vocative_senhor"])


if __name__ == "__main__":
    unittest.main()
