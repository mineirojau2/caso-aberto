"""Logic of the listening test kit (CLAUDE.md Phase 7, tools/listening_test).

Flow: cases -> blinded plan (sample ids, prosody, segments) -> synthesis (any
backend with ``synthesize_pcm``) -> public sample list for the volunteer form ->
analysis of the returned ratings against the private key.

Nothing here produces listening scores. Results only exist after real volunteers rate real audio.
"""

from __future__ import annotations

import hashlib
import io
import json
import wave
from collections import Counter
from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Protocol

from caso_training.prosody import (
    Segment,
    Silence,
    Speech,
    VoiceConfig,
    map_policy_to_prosody,
    neutral_prosody,
    plan_segments,
)

VARIANTS: tuple[str, ...] = ("prosody", "flat")
LIE_ANSWERS: tuple[str, ...] = ("sim", "nao", "nao_sei")
NATURALNESS_RANGE: tuple[int, int] = (1, 5)
DEFAULT_SEED: int = 20261201
SAMPLE_MARK: str = "SAMPLE"


class SpeechBackend(Protocol):
    """Anything that turns text into 16-bit mono PCM at a known sample rate."""

    def sample_rate_for(self, voice_id: str) -> int: ...

    def synthesize_pcm(self, text: str, voice_id: str, length_scale: float) -> bytes: ...


@dataclass(frozen=True)
class PlannedSample:
    sample_id: str
    case_id: str
    character: str
    character_label: str
    variant: str
    voice_id: str
    is_lie: bool
    prosody: dict[str, Any]
    segments: tuple[Segment, ...]
    text: str

    @property
    def file_name(self) -> str:
        return f"{SAMPLE_MARK}_{self.sample_id}.wav"


def _sample_id(seed: int, case_id: str, variant: str) -> str:
    digest = hashlib.sha256(f"{seed}:{case_id}:{variant}".encode("utf-8")).hexdigest()
    return digest[:8].upper()


def build_plan(
    cases: Iterable[Mapping[str, Any]],
    config: VoiceConfig,
    seed: int = DEFAULT_SEED,
) -> list[PlannedSample]:
    """Build one prosody sample and one flat (neutral) sample per case.

    Sample ids are hashes of the seed, case and variant, so they are stable across
    runs and do not reveal the condition. The list is sorted by id, so the order
    does not follow the cases.
    """
    plan: list[PlannedSample] = []
    for case in cases:
        case_id = str(case["case_id"])
        character = str(case["character"])
        voice = config.voice_for(character)
        if voice is None:  # pragma: no cover - voice_for returns None only for a None id
            raise KeyError(character)
        for variant in VARIANTS:
            if variant == "prosody":
                prosody = map_policy_to_prosody(case["policy"], character, config)
            else:
                prosody = neutral_prosody(config)
            plan.append(
                PlannedSample(
                    sample_id=_sample_id(seed, case_id, variant),
                    case_id=case_id,
                    character=character,
                    character_label=str(case.get("character_label", character)),
                    variant=variant,
                    voice_id=voice.voice_id,
                    is_lie=bool(case["is_lie"]),
                    prosody=prosody,
                    segments=tuple(plan_segments(str(case["text"]), prosody)),
                    text=str(case["text"]),
                )
            )
    ids = [s.sample_id for s in plan]
    if len(set(ids)) != len(ids):
        raise ValueError("sample id collision in the plan; change the seed")
    return sorted(plan, key=lambda s: s.sample_id)


def private_key(plan: Iterable[PlannedSample]) -> dict[str, Any]:
    """Condition of each sample. Keep this away from volunteers."""
    return {
        s.sample_id: {
            "case_id": s.case_id,
            "character": s.character,
            "variant": s.variant,
            "is_lie": s.is_lie,
            "prosody": s.prosody,
        }
        for s in plan
    }


def public_samples(plan: Iterable[PlannedSample]) -> list[dict[str, str]]:
    """What the volunteer form may see: id, audio file and character label.

    No text, condition, lie flag or prosody values.
    """
    return [
        {
            "id": s.sample_id,
            "file": f"audio/{s.file_name}",
            "character": s.character_label,
        }
        for s in plan
    ]


def render_pcm(segments: Iterable[Segment], backend: SpeechBackend, voice_id: str) -> bytes:
    """Render segments in order. Each speech segment is one sentence, so the output can stream."""
    rate = backend.sample_rate_for(voice_id)
    out = bytearray()
    for segment in segments:
        if isinstance(segment, Silence):
            out += b"\x00\x00" * round(rate * segment.ms / 1000)
        elif isinstance(segment, Speech):
            out += backend.synthesize_pcm(segment.text, voice_id, segment.length_scale)
    return bytes(out)


def pcm_to_wav(pcm: bytes, sample_rate: int) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm)
    return buffer.getvalue()


def render_form(samples: list[dict[str, str]], template: str) -> str:
    """Insert the public sample list into the static form template."""
    payload = json.dumps(samples, ensure_ascii=False).replace("</", "<\\/")
    if template.count("__SAMPLES__") != 1:
        raise ValueError("form template must contain exactly one __SAMPLES__ placeholder")
    return template.replace("__SAMPLES__", payload)


@dataclass(frozen=True)
class VariantSummary:
    ratings: int
    mean_naturalness: float | None
    lie_yes_rate_when_lying: float | None
    lie_yes_rate_when_truthful: float | None


def analyze(rows: Iterable[Mapping[str, str]], key: Mapping[str, Any]) -> dict[str, Any]:
    """Summarise ratings per variant against the private key.

    ``rows`` are CSV rows with ``sample_id``, ``naturalness`` (1 to 5) and
    ``lie_guess`` (sim, nao, nao_sei). Invalid rows and unknown ids are counted,
    not used. Empty groups report ``None`` instead of a number.
    """
    low, high = NATURALNESS_RANGE
    grouped: dict[str, list[tuple[int, str, bool]]] = {v: [] for v in VARIANTS}
    skipped: Counter[str] = Counter()
    for row in rows:
        entry = key.get(str(row.get("sample_id", "")))
        if entry is None:
            skipped["unknown_sample"] += 1
            continue
        try:
            naturalness = int(row["naturalness"])
        except (KeyError, ValueError):
            skipped["bad_naturalness"] += 1
            continue
        guess = str(row.get("lie_guess", ""))
        if not low <= naturalness <= high or guess not in LIE_ANSWERS:
            skipped["invalid_value"] += 1
            continue
        grouped[entry["variant"]].append((naturalness, guess, bool(entry["is_lie"])))

    summary: dict[str, Any] = {}
    for variant, items in grouped.items():
        summary[variant] = _summarise(items)
    return {"variants": summary, "skipped": dict(skipped)}


def _summarise(items: list[tuple[int, str, bool]]) -> dict[str, Any]:
    lying = [g == "sim" for _, g, is_lie in items if is_lie]
    truthful = [g == "sim" for _, g, is_lie in items if not is_lie]
    result = VariantSummary(
        ratings=len(items),
        mean_naturalness=(sum(n for n, _, _ in items) / len(items)) if items else None,
        lie_yes_rate_when_lying=(sum(lying) / len(lying)) if lying else None,
        lie_yes_rate_when_truthful=(sum(truthful) / len(truthful)) if truthful else None,
    )
    return {
        "ratings": result.ratings,
        "mean_naturalness": result.mean_naturalness,
        "lie_yes_rate_when_lying": result.lie_yes_rate_when_lying,
        "lie_yes_rate_when_truthful": result.lie_yes_rate_when_truthful,
    }
