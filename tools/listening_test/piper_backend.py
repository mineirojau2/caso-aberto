"""Piper TTS adapter for the listening kit (internal test runtime).

Piper (OHF-Voice/piper1-gpl) is GPL-3.0-or-later and embeds espeak-ng (GPL-3.0).
The founder's decision of 2026-12-01 keeps Piper as the internal test runtime
only (docs/decisions/0004-speech-synthesis-runtime.md, docs/third_party.md).

It is NOT a dependency of this repository. It is imported only here, at run
time, with ``--backend piper``. Do not ship Piper, its voices or this kit's
audio. The voice ``edresson`` is not for commercial use and must not be used.

Untested with a real voice model: the Piper voice from the pipeline spike
(pt_BR-cadu-medium) is not in the repository. Treat the first run as a check
of this adapter. The Python API used here follows the piper1-gpl documentation.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any


class PiperBackend:
    def __init__(self, voice_dir: Path) -> None:
        # Lazy import: the rest of the kit runs without Piper installed.
        from piper import PiperVoice, SynthesisConfig  # type: ignore[import-not-found]

        self._voice_cls: Any = PiperVoice
        self._config_cls: Any = SynthesisConfig
        self._voice_dir = voice_dir
        self._voices: dict[str, Any] = {}

    def _voice(self, voice_id: str) -> Any:
        if voice_id not in self._voices:
            model = self._voice_dir / f"{voice_id}.onnx"
            if not model.is_file():
                raise FileNotFoundError(f"voice model missing: {model}")
            self._voices[voice_id] = self._voice_cls.load(str(model))
        return self._voices[voice_id]

    def sample_rate_for(self, voice_id: str) -> int:
        return int(self._voice(voice_id).config.sample_rate)

    def synthesize_pcm(self, text: str, voice_id: str, length_scale: float) -> bytes:
        voice = self._voice(voice_id)
        syn_config = self._config_cls(length_scale=length_scale)
        chunks = [
            chunk.audio_int16_bytes for chunk in voice.synthesize(text, syn_config=syn_config)
        ]
        return b"".join(chunks)
