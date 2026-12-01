"""The approved teacher for Phase 5 data: Qwen2.5-7B-Instruct, pinned revision (CLAUDE.md rule 3).

Approved by the founder on 2026-12-01 after its licence was read at source (docs/third_party.md).
The revision is the commit of the Hugging Face repo checked that day. Generation is greedy, so a
repeat run with the same revision gives the same lines. Torch and transformers are imported lazily.
"""

from __future__ import annotations

from pathlib import Path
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

    def count_tokens(self, text: str) -> int:
        return len(self._tokenizer.encode(text))


# Quantized teacher for the GPU run (RTX 4060, 8 GB VRAM). Official Qwen GGUF of the same model.
GGUF_REPO = "Qwen/Qwen2.5-7B-Instruct-GGUF"
GGUF_REVISION = "bb5d59e06d9551d752d08b292a50eb208b07ab1f"
GGUF_FILES: tuple[str, ...] = (
    "qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf",
    "qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf",
)


def fetch_gguf(model_dir: Path) -> list[Path]:
    """Download the pinned Q4_K_M shards (about 4.7 GB) into ``model_dir``. Skips existing files."""
    import urllib.request

    model_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for name in GGUF_FILES:
        target = model_dir / name
        if not target.exists():
            url = f"https://huggingface.co/{GGUF_REPO}/resolve/{GGUF_REVISION}/{name}"
            urllib.request.urlretrieve(url, target)  # noqa: S310 - fixed https URL, pinned revision
        paths.append(target)
    return paths


class GgufTeacher:
    """Qwen2.5-7B-Instruct Q4_K_M through llama-cpp-python, greedy, offloaded to the GPU when possible."""

    def __init__(self, model_dir: Path, n_gpu_layers: int = -1, n_threads: int = 4) -> None:
        from llama_cpp import Llama

        self.n_threads = n_threads
        self.name = f"{GGUF_REPO}@{GGUF_REVISION[:7]} (Q4_K_M, llama.cpp, gpu_layers={n_gpu_layers}, threads={n_threads}, greedy)"
        self._llm = Llama(
            model_path=str(model_dir / GGUF_FILES[0]),
            n_gpu_layers=n_gpu_layers,
            n_ctx=2048,
            n_threads=n_threads,
            verbose=False,
        )

    def generate(self, messages: list[dict[str, str]], max_new_tokens: int) -> str:
        out: Any = self._llm.create_chat_completion(
            messages=messages, max_tokens=max_new_tokens, temperature=0.0
        )
        return str(out["choices"][0]["message"]["content"]).strip()

    def count_tokens(self, text: str) -> int:
        return len(self._llm.tokenize(text.encode("utf-8"), add_bos=False))
