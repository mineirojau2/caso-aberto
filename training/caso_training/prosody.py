"""PolicyAction -> ProsodySpec mapping and per-character vocal tells (CLAUDE.md section 5.5).

The numbers live in ``training/configs/voice_phase7.json``, validated against
``schemas/voice_config.schema.json``. The mapping is deterministic: the same
action and character always produce the same ``ProsodySpec``.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final, Mapping, Union

from jsonschema import Draft202012Validator

from caso_training.contracts import validate

REPO_ROOT: Final = Path(__file__).resolve().parents[2]
VOICE_CONFIG_PATH: Final = REPO_ROOT / "training" / "configs" / "voice_phase7.json"
VOICE_CONFIG_SCHEMA_PATH: Final = REPO_ROOT / "schemas" / "voice_config.schema.json"

# Bounds of ProsodySpec (schemas/remaining.schema.json). Clamping keeps every spec valid.
RATE_BOUNDS: Final = (0.5, 1.5)
PAUSE_BOUNDS: Final = (0, 2000)
PITCH_BOUNDS: Final = (-6.0, 6.0)
HESITATION_BOUNDS: Final = (0.0, 1.0)

# Extra silence, at full hesitation, inserted between sentences.
HESITATION_MAX_MS: Final = 400


@dataclass(frozen=True)
class Prosody:
    rate: float
    pause_ms: float
    pitch_shift: float
    hesitation: float


@dataclass(frozen=True)
class ActDelta:
    rate: float
    pause_ms: float
    hesitation: float


@dataclass(frozen=True)
class Tell:
    """A vocal tell: how a character's voice gives away nervousness or pressure."""

    enabled: bool
    active_acts: frozenset[str]
    active_emotions: frozenset[str]
    min_intensity: float
    pause_before_ms: float
    hesitation_gain: float
    rate_gain: float
    pitch_shift: float

    def applies(self, act: str, emotion: str, intensity: float) -> bool:
        if not self.enabled or intensity < self.min_intensity:
            return False
        return act in self.active_acts or emotion in self.active_emotions


@dataclass(frozen=True)
class CharacterVoice:
    voice_id: str
    tell: Tell


@dataclass(frozen=True)
class VoiceConfig:
    neutral: Prosody
    emotions: dict[str, Prosody]
    acts: dict[str, ActDelta]
    characters: dict[str, CharacterVoice]

    def voice_for(self, character_id: str | None) -> CharacterVoice | None:
        if character_id is None:
            return None
        if character_id not in self.characters:
            raise KeyError(f"no voice configured for character: {character_id}")
        return self.characters[character_id]


def _prosody(raw: Mapping[str, Any]) -> Prosody:
    return Prosody(
        rate=float(raw["rate"]),
        pause_ms=float(raw["pause_ms"]),
        pitch_shift=float(raw["pitch_shift"]),
        hesitation=float(raw["hesitation"]),
    )


def _tell(raw: Mapping[str, Any]) -> Tell:
    return Tell(
        enabled=bool(raw["enabled"]),
        active_acts=frozenset(raw.get("active_acts", [])),
        active_emotions=frozenset(raw.get("active_emotions", [])),
        min_intensity=float(raw.get("min_intensity", 0.0)),
        pause_before_ms=float(raw.get("pause_before_ms", 0)),
        hesitation_gain=float(raw.get("hesitation_gain", 0.0)),
        rate_gain=float(raw.get("rate_gain", 0.0)),
        pitch_shift=float(raw.get("pitch_shift", 0.0)),
    )


def load_voice_config(path: Path = VOICE_CONFIG_PATH) -> VoiceConfig:
    """Load and validate the voice configuration. Raises ``ValueError`` if it is invalid."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    schema = json.loads(VOICE_CONFIG_SCHEMA_PATH.read_text(encoding="utf-8"))
    errors = sorted(Draft202012Validator(schema).iter_errors(raw), key=lambda e: list(e.path))
    if errors:
        details = "; ".join(f"{'/'.join(str(p) for p in e.path)}: {e.message}" for e in errors)
        raise ValueError(f"invalid voice config {path.name}: {details}")
    return VoiceConfig(
        neutral=_prosody(raw["neutral"]),
        emotions={name: _prosody(v) for name, v in raw["emotions"].items()},
        acts={
            name: ActDelta(
                rate=float(v["rate_delta"]),
                pause_ms=float(v["pause_ms_delta"]),
                hesitation=float(v["hesitation_delta"]),
            )
            for name, v in raw["acts"].items()
        },
        characters={
            name: CharacterVoice(voice_id=v["voice_id"], tell=_tell(v["tells"]))
            for name, v in raw["characters"].items()
        },
    )


def _lerp(neutral: float, target: float, intensity: float) -> float:
    return neutral + (target - neutral) * intensity


def _clamp(value: float, bounds: tuple[float, float]) -> float:
    return min(max(value, bounds[0]), bounds[1])


def neutral_prosody(config: VoiceConfig) -> dict[str, Any]:
    """ProsodySpec with no emotion, act or tell applied. Used as the flat baseline."""
    return _to_spec(
        config.neutral.rate,
        config.neutral.pause_ms,
        config.neutral.pitch_shift,
        config.neutral.hesitation,
    )


def _to_spec(rate: float, pause_ms: float, pitch: float, hesitation: float) -> dict[str, Any]:
    spec: dict[str, Any] = {
        "schema_version": "0.1",
        "rate": round(_clamp(rate, RATE_BOUNDS), 2),
        "pause_ms": int(round(_clamp(pause_ms, PAUSE_BOUNDS))),
        "pitch_shift": round(_clamp(pitch, PITCH_BOUNDS), 2),
        "hesitation": round(_clamp(hesitation, HESITATION_BOUNDS), 2),
    }
    errors = validate("ProsodySpec", spec)
    if errors:  # Unreachable after clamping; kept as a guard against contract drift.
        raise AssertionError(f"ProsodySpec out of contract: {errors}")
    return spec


def map_policy_to_prosody(
    action: Mapping[str, Any],
    character_id: str | None = None,
    config: VoiceConfig | None = None,
) -> dict[str, Any]:
    """Turn a PolicyAction into a ProsodySpec for one character.

    Steps: interpolate the emotion from neutral by intensity, add the act's delta,
    then add the character's tell if it applies. Values are clamped to the contract.
    """
    errors = validate("PolicyAction", dict(action))
    if errors:
        raise ValueError(f"invalid PolicyAction: {errors}")
    cfg = config if config is not None else load_voice_config()
    act = str(action["act"])
    emotion = str(action["emotion"])
    intensity = float(action["intensity"])

    target = cfg.emotions[emotion]
    rate = _lerp(cfg.neutral.rate, target.rate, intensity)
    pause = _lerp(cfg.neutral.pause_ms, target.pause_ms, intensity)
    pitch = _lerp(cfg.neutral.pitch_shift, target.pitch_shift, intensity)
    hesitation = _lerp(cfg.neutral.hesitation, target.hesitation, intensity)

    delta = cfg.acts[act]
    rate += delta.rate
    pause += delta.pause_ms
    hesitation += delta.hesitation

    character = cfg.voice_for(character_id)
    if character is not None and character.tell.applies(act, emotion, intensity):
        tell = character.tell
        rate += tell.rate_gain * intensity
        pause += tell.pause_before_ms * intensity
        hesitation += tell.hesitation_gain * intensity
        pitch += tell.pitch_shift * intensity

    return _to_spec(rate, pause, pitch, hesitation)


# --- Segment planning (streaming by sentence) -------------------------------

SENTENCE_RE: Final = re.compile(r"[^.!?…]+[.!?…]*")


@dataclass(frozen=True)
class Speech:
    text: str
    length_scale: float  # Piper convention: above 1 is slower, so 1 / rate
    pitch_shift: float


@dataclass(frozen=True)
class Silence:
    ms: int


Segment = Union[Speech, Silence]


def split_sentences(text: str) -> list[str]:
    sentences = [s.strip() for s in SENTENCE_RE.findall(text)]
    return [s for s in sentences if s]


def plan_segments(text: str, prosody: Mapping[str, Any]) -> list[Segment]:
    """Split a reply into speech and silence, one sentence at a time.

    A leading pause of ``pause_ms`` comes before the first sentence. Between
    sentences the pause is half of ``pause_ms``, plus a hesitation gap.
    """
    sentences = split_sentences(text)
    if not sentences:
        raise ValueError("cannot plan an empty reply")
    rate = float(prosody["rate"])
    pause = int(prosody["pause_ms"])
    hesitation_ms = round(float(prosody["hesitation"]) * HESITATION_MAX_MS)
    length_scale = round(1.0 / rate, 3)
    pitch = float(prosody["pitch_shift"])

    segments: list[Segment] = [Silence(pause)] if pause > 0 else []
    for index, sentence in enumerate(sentences):
        if index > 0:
            gap = pause // 2 + hesitation_ms
            if gap > 0:
                segments.append(Silence(gap))
        segments.append(Speech(sentence, length_scale, pitch))
    return segments
