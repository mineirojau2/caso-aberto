"""Boca v0: a small general-purpose instruct model with a structured prompt (CLAUDE.md 5.4).

The prompt carries the character sheet, the act, the content to communicate and the
emotion. The character's secret is deliberately left out of the prompt, so the model
cannot leak it. The reply is checked by the text loop, never trusted as is.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Protocol

from caso_training.dialogue.policy_rules import Question

MODEL_ID = "Qwen/Qwen2.5-0.5B-Instruct"
# Commit of the Hugging Face repo checked on 2026-12-01 (license: apache-2.0).
MODEL_REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"
MAX_NEW_TOKENS = 80

ACT_GLOSS = {
    "reveal": "responda à pergunta com a informação do conteúdo, sem rodeios",
    "deny": "negue a acusação e diga apenas a versão do conteúdo",
    "deflect": "desconverse, sem dar nenhum lugar nem horário",
    "omit": "não dê a informação",
    "get_angry": "demonstre irritação",
    "concede": "admita o que foi dito",
}
EMOTION_GLOSS = {
    "neutral": "neutra",
    "nervous": "nervosa",
    "angry": "irritada",
    "calm": "calma",
    "sad": "triste",
    "amused": "divertida",
}


class Generator(Protocol):
    """Anything that turns chat messages into a reply."""

    name: str

    def generate(self, messages: list[dict[str, str]], max_new_tokens: int) -> str: ...


def sheet_for(character: dict[str, Any]) -> dict[str, Any]:
    """A CharacterSheet (schema 0.1) built from the case's character entry.

    The case has no personality or speech fields yet, so the sheet uses the role only.
    """
    cid = str(character["id"])
    role = str(character["role"])
    return {
        "schema_version": "0.1",
        "id": cid,
        "name": cid.replace("_", " ").title(),
        "personality": [f"{role} de uma pensão de 1958", "reservada", "educada"],
        "speech_style": ["frases curtas", "tom de conversa do dia a dia"],
        "voice": {"voice_id": f"placeholder_{cid}"},
        "secrets": [],
        "tells": [],
    }


def build_messages(
    sheet: dict[str, Any], act: dict[str, Any], question: Question, max_words: int
) -> list[dict[str, str]]:
    """Chat messages (system + user) for one line of dialogue."""
    emotion = act["emotion"]
    system = (
        f"Você é {sheet['name']}, {sheet['personality'][0]}. "
        f"Personalidade: {', '.join(sheet['personality'][1:])}. "
        f"Estilo de fala: {', '.join(sheet['speech_style'])}. "
        f"Fale em português do Brasil, em uma ou duas frases, com no máximo {max_words} palavras. "
        "Responda apenas com a fala do personagem, sem aspas, sem explicações e sem comentar "
        "que é uma IA."
    )
    user = (
        f"Pergunta do detetive: {question.text()}\n"
        f"Ato: {ACT_GLOSS[act['act']]}.\n"
        f"Conteúdo a comunicar: {act['content']}.\n"
        f"Emoção: {EMOTION_GLOSS[emotion['label']]}.\n"
        "Não cite nenhum lugar ou horário além dos que estão no conteúdo."
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


class ScriptedGenerator:
    """Returns fixed replies in order. Only for tests; it is not a model and makes no claims."""

    name = "scripted (tests only)"

    def __init__(self, replies: list[str]) -> None:
        if not replies:
            raise ValueError("ScriptedGenerator needs at least one reply")
        self._replies = replies
        self._index = 0

    def generate(self, messages: list[dict[str, str]], max_new_tokens: int) -> str:
        reply = self._replies[self._index % len(self._replies)]
        self._index += 1
        return reply


def check_local_model_folder(model_path: str) -> Path:
    """The folder of a local checkpoint. Raises FileNotFoundError; never falls back to the hub."""
    folder = Path(model_path)
    if not folder.is_dir():
        raise FileNotFoundError(f"pasta do modelo não encontrada: {model_path}")
    return folder


class QwenGenerator:
    """Qwen2.5-0.5B-Instruct through transformers, greedy decoding, CPU.

    Imported lazily: the base test suite does not need torch or transformers.
    This runs fp32 weights, not the Q4_K_M GGUF of the Phase 1 spike (see ADR 0009).
    """

    def __init__(self, model_id: str = MODEL_ID, revision: str = MODEL_REVISION) -> None:
        """``model_id`` is a Hugging Face id (pinned by ``revision``) or a local folder.

        A local folder is loaded as it is, with no revision. If it has no tokenizer files, the
        tokenizer of the base model at the pinned revision is used.
        """
        if model_id != MODEL_ID:
            # Only the pinned base model may come from the hub. Any other value must be a local
            # folder, and a missing one stops here instead of being fetched from the internet.
            check_local_model_folder(model_id)
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self._torch = torch
        local = Path(model_id).is_dir()
        load_revision: str | None = None if local else revision
        self.name = (
            f"{model_id} (local folder, transformers fp32, CPU, greedy)"
            if local
            else f"{model_id}@{revision[:7]} (transformers fp32, CPU, greedy)"
        )
        try:
            self._tokenizer = AutoTokenizer.from_pretrained(model_id, revision=load_revision)
        except (OSError, ValueError):
            self._tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, revision=MODEL_REVISION)
        self._model = AutoModelForCausalLM.from_pretrained(
            model_id, revision=load_revision, dtype=torch.float32
        )
        self._model.eval()

    def generate(self, messages: list[dict[str, str]], max_new_tokens: int) -> str:
        tok = self._tokenizer
        text = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = tok(text, return_tensors="pt")
        with self._torch.no_grad():
            out = self._model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                pad_token_id=tok.eos_token_id,
            )
        new_tokens = out[0, inputs["input_ids"].shape[1] :]
        return str(tok.decode(new_tokens, skip_special_tokens=True)).strip()


def timed_generate(
    generator: Generator, messages: list[dict[str, str]], max_new_tokens: int = MAX_NEW_TOKENS
) -> tuple[str, float]:
    """Reply text and the wall-clock time in milliseconds (host CPU, not a device measure)."""
    start = time.perf_counter()
    reply = generator.generate(messages, max_new_tokens)
    return reply, (time.perf_counter() - start) * 1000.0
