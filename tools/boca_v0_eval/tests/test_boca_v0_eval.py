"""Tests for the Boca v0 sample run. No model, no torch, no GUI: they use synthetic pairs."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import boca_v0_eval as core  # noqa: E402


def make_pair(i: int, act: str = "reveal", label: str = "calm", question: str = "Onde você estava às 20:10?") -> tuple[dict, dict]:
    """A SYNTHETIC pair: (validation_chat record, structured split record) with the same pair_id."""
    system = (
        "Você é Lia, motorista na Pensão Santa Clara. Personalidade: tímida, reservada. "
        "Estamos na Pensão Santa Clara, em 1962. Alguém furtou o broche de esmeralda de Dona Lurdes."
    )
    user = (
        f"Pergunta do detetive: {question}\n"
        "Fatos que você conhece e pode usar (não invente nada além deles):\n- você estava na cozinha às 20:10.\n"
        f"Ato: {core.ACT_GLOSS[act]}.\n"
        "Conteúdo a comunicar: estava na cozinha às 20:10.\n"
        f"Emoção (mostre pelo jeito de falar, sem dizer o nome dela): {core.EMOTION_GLOSS[label]} (leve).\n"
        "Não cite nenhum lugar ou horário que não esteja no conteúdo."
    )
    pid = f"case{i:05d}-00"
    chat = {
        "sft_version": "0.1",
        "pair_id": pid,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
            {"role": "assistant", "content": "Estava na cozinha às 20:10, senhor."},
        ],
    }
    struct = {
        "pair_id": pid,
        "speaker": "lia",
        "act": {"act": act, "content": "estava na cozinha às 20:10", "emotion": {"label": label, "intensity": 0.2}},
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "target": "Estava na cozinha às 20:10, senhor.",
    }
    return chat, struct


def make_rec(i: int, **kw) -> dict:
    return make_pair(i, **kw)[0]


class PrepareTest(unittest.TestCase):
    def test_reads_role_question_and_act(self) -> None:
        p = core.prepare(*make_pair(3))
        self.assertEqual(p.role, "motorista")
        self.assertEqual(p.question, "Onde você estava às 20:10?")
        self.assertEqual(p.speaker, "lia")
        self.assertEqual(p.case, "case00003")
        self.assertEqual(p.act["act"], "reveal")

    def test_unknown_act_is_refused(self) -> None:
        rec, struct = make_pair(3)
        struct["act"]["act"] = "shout"
        with self.assertRaises(ValueError):
            core.prepare(rec, struct)

    def test_pair_mismatch_is_refused(self) -> None:
        rec, _ = make_pair(3)
        _, other = make_pair(4)
        with self.assertRaises(ValueError):
            core.prepare(rec, other)

    def test_other_split_format_is_refused(self) -> None:
        rec, struct = make_pair(3)
        rec["messages"] = rec["messages"][:2]  # no assistant reply at the end
        with self.assertRaises(ValueError):
            core.prepare(rec, struct)

    def test_missing_question_is_refused(self) -> None:
        rec, struct = make_pair(3)
        rec["messages"][1]["content"] = "sem pergunta aqui"
        struct["messages"][1]["content"] = "sem pergunta aqui"
        with self.assertRaises(ValueError):
            core.prepare(rec, struct)


class PromptTest(unittest.TestCase):
    def test_boca_prompt_structure(self) -> None:
        msgs = core.boca_messages(core.prepare(*make_pair(3)))
        self.assertEqual([m["role"] for m in msgs], ["system", "user"])
        self.assertIn("Você é Lia, motorista de uma pensão de 1958.", msgs[0]["content"])
        self.assertIn("no máximo 30 palavras", msgs[0]["content"])
        self.assertIn("Pergunta do detetive: Onde você estava às 20:10?", msgs[1]["content"])
        self.assertIn("Ato: responda à pergunta com a informação do conteúdo, sem rodeios.", msgs[1]["content"])
        self.assertIn("Emoção: calma.", msgs[1]["content"])
        # the character's secret or the SFT prompt text must not be in the Boca prompt
        self.assertNotIn("Fatos que você conhece", msgs[1]["content"])

    def test_every_act_and_emotion_has_a_gloss(self) -> None:
        for act in core.ACT_GLOSS:
            for label in core.EMOTION_GLOSS:
                core.boca_messages(core.prepare(*make_pair(1, act=act, label=label)))


class ChecksTest(unittest.TestCase):
    def test_vocative_and_time_checks(self) -> None:
        rec = make_rec(3)
        row = {"reply": "Estava na cozinha às 20:10, senhor.", "hit_max_tokens": False}
        c = core.checks(row, rec, venues={"Pensão Santa Clara", "Hotel Azul"})
        self.assertTrue(c["vocative_senhor"])
        self.assertFalse(c["time_mismatch"])
        self.assertFalse(c["empty"])
        self.assertFalse(c["truncated"])
        self.assertEqual(set(core.CHECK_KEYS) - set(c), set())

    def test_wrong_year_and_wrong_place_are_flagged(self) -> None:
        rec = make_rec(3)
        row = {"reply": "Estava no Hotel Azul em 1958.", "hit_max_tokens": True}
        c = core.checks(row, rec, venues={"Pensão Santa Clara", "Hotel Azul"})
        self.assertTrue(c["room_mismatch"])
        self.assertTrue(c["time_mismatch"])
        self.assertTrue(c["truncated"])

    def test_check_keys_match_the_eval_harness(self) -> None:
        self.assertEqual(core.CHECK_KEYS, [
            "empty", "truncated", "room_mismatch", "time_mismatch", "detective_tu_voce",
            "vocative_senhor", "addr_o_senhor_info", "duplicate_lines", "over_60_words_info",
            "over_3_sentences_info",
        ])


class FakeGenerator:
    def __init__(self) -> None:
        self.calls = 0

    def generate(self, messages, max_new_tokens):
        assert max_new_tokens == core.MAX_NEW == 120
        self.calls += 1
        return "Estava na cozinha às 20:10, senhor.", 12, True


class RunTest(unittest.TestCase):
    def test_run_writes_replies_and_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            recs = [make_rec(i) for i in range(4)]
            val = root / "validation_chat.jsonl"
            val.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in recs) + "\n", encoding="utf-8")
            struct = root / "structured.jsonl"
            struct.write_text("\n".join(json.dumps(make_pair(i)[1], ensure_ascii=False) for i in range(4)) + "\n",
                              encoding="utf-8")
            out = root / core.OUT_DIR_NAME
            out.mkdir(parents=True)
            sample = [{"row": i, "pair_id": recs[i]["pair_id"], "case": recs[i]["pair_id"].rsplit("-", 1)[0]}
                      for i in (0, 2)]
            (out / core.SAMPLE_FILE).write_text("\n".join(json.dumps(s) for s in sample) + "\n", encoding="utf-8")

            gen = FakeGenerator()
            summary = core.run(val, struct, out, gen)

            self.assertEqual(gen.calls, 2)
            self.assertEqual(summary["sample_size"], 2)
            checks_rows = [json.loads(x) for x in (out / core.CHECKS_FILE).read_text(encoding="utf-8").splitlines()]
            self.assertEqual([r["pair_id"] for r in checks_rows], [recs[0]["pair_id"], recs[2]["pair_id"]])
            self.assertTrue(all(r["vocative_senhor"] for r in checks_rows))
            replies = [json.loads(x) for x in (out / core.REPLIES_FILE).read_text(encoding="utf-8").splitlines()]
            self.assertEqual(replies[0]["player"], "Onde você estava às 20:10?")
            self.assertFalse(replies[0]["hit_max_tokens"])
            self.assertEqual(summary["counts"]["vocative_senhor"], 2)

    def test_sample_row_mismatch_is_refused(self) -> None:
        recs = [make_rec(0), make_rec(1)]
        with self.assertRaises(ValueError):
            core.sample_records(recs, [{"row": 1, "pair_id": "case00000-00", "case": "case00000"}])


class PreflightTest(unittest.TestCase):
    def test_missing_files_block_start(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            items = core.preflight(root, root / "nada.jsonl", root / "nada2.jsonl", root / core.OUT_DIR_NAME)
            self.assertFalse(core.can_start(items))
            names_failing = {i.name for i in items if not i.ok and i.blocking}
            self.assertIn("Arquivo de validação", names_failing)
            self.assertIn("Amostra fixa", names_failing)

    def test_model_cache_missing_is_only_a_warning(self) -> None:
        old = dict(os.environ)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                os.environ["HF_HOME"] = tmp
                os.environ.pop("HF_HUB_CACHE", None)
                self.assertIsNone(core.hf_cache_snapshot(core.MODEL_ID, core.MODEL_REVISION))
                model_items = [i for i in core.preflight(Path(tmp), Path(tmp) / "x", Path(tmp) / "z", Path(tmp) / "y")
                               if i.name.startswith("Modelo")]
                self.assertEqual(len(model_items), 1)
                self.assertFalse(model_items[0].ok)
                self.assertFalse(model_items[0].blocking)
        finally:
            os.environ.clear()
            os.environ.update(old)


if __name__ == "__main__":
    unittest.main()
