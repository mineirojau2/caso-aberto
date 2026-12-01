"""The approved teacher for Phase 5 data: Qwen2.5-7B-Instruct, pinned revision (CLAUDE.md rule 3).

Approved by the founder on 2026-12-01 after its licence was read at source (docs/third_party.md).
The revision is the commit of the Hugging Face repo checked that day. Generation is greedy, so a
repeat run with the same revision gives the same lines. Torch and transformers are imported lazily.
"""

from __future__ import annotations

from typing import Any

TEACHER_MODEL = "Qwen/Qwen2.5-7B-Instruct"
TEACHER_REVISION = "a09a35458c702b33eeacc393d103063234e8bc28"


class QwenTeacher:
    """Qwen2.5-7B-Instruct through transformers. Needs torch and about 16 GB of memory in bf16."""

    def __init__(self, device: str | None = None) -> None:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self._torch = torch
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.name = (
            f"{TEACHER_MODEL}@{TEACHER_REVISION[:7]} (transformers bf16, {self.device}, greedy)"
        )
        self._tokenizer = AutoTokenizer.from_pretrained(TEACHER_MODEL, revision=TEACHER_REVISION)
        self._model = AutoModelForCausalLM.from_pretrained(
            TEACHER_MODEL, revision=TEACHER_REVISION, dtype=torch.bfloat16
        ).to(self.device)
        self._model.eval()

    def generate(self, messages: list[dict[str, str]], max_new_tokens: int) -> str:
        tok: Any = self._tokenizer
        text = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = tok(text, return_tensors="pt").to(self.device)
        with self._torch.no_grad():
            out = self._model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                pad_token_id=tok.eos_token_id,
            )
        new_tokens = out[0, inputs["input_ids"].shape[1] :]
        return str(tok.decode(new_tokens, skip_special_tokens=True)).strip()
