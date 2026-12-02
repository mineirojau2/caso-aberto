"""Streaming orchestrator: reference logic for Phase 8.

This is a pure-Python reference of the behaviour the on-device orchestrator must
have (speculative response on partial STT, barge-in, device profile, per-stage
timeline). The Kotlin/C++ implementation in `engine/orchestrator/` has to match it.

Stages are injected as callables, so the logic is tested with fakes in CI. The real
ear, mind, mouth and voice modules arrive in phases 2 to 7.
"""

from __future__ import annotations

import asyncio
import statistics
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Coroutine, Sequence
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

Clock = Callable[[], float]
Think = Callable[[str], Coroutine[Any, Any, str]]
Speak = Callable[[str], AsyncIterator[str]]
Synthesize = Callable[[str], AsyncIterator[bytes]]
Emit = Callable[[bytes], Awaitable[None]]

# Timeline mark names. The order is the order of the pipeline.
MARK_SPEECH_END = "speech_end"
MARK_FINAL_STT = "final_stt"
MARK_MIND_DONE = "mind_done"
MARK_FIRST_SENTENCE = "first_sentence"
MARK_FIRST_AUDIO = "first_audio"

# The CLAUDE.md protocol asks for at least 3 repetitions per scenario.
MIN_REPETITIONS = 3


def normalize(text: str) -> str:
    """Lowercase, keep letters and digits, collapse spaces."""
    kept = "".join(ch.lower() if ch.isalnum() else " " for ch in text)
    return " ".join(kept.split())


def same_intent(a: str, b: str) -> bool:
    """Default intent check: the same text after normalization."""
    return normalize(a) == normalize(b)


@dataclass
class Timeline:
    """Wall-clock marks for one turn. The first occurrence of a mark wins."""

    clock: Clock = time.perf_counter
    marks: dict[str, float] = field(default_factory=dict)

    def mark(self, name: str) -> None:
        if name not in self.marks:
            self.marks[name] = self.clock()

    def elapsed_ms(self, start: str, end: str) -> float | None:
        if start not in self.marks or end not in self.marks:
            return None
        return (self.marks[end] - self.marks[start]) * 1000.0


@dataclass
class TurnStats:
    speculations: int = 0
    hits: int = 0
    misses: int = 0
    interruptions: int = 0


@dataclass(frozen=True)
class Stages:
    think: Think
    speak: Speak
    synthesize: Synthesize
    same_intent: Callable[[str, str], bool] = same_intent


class Orchestrator:
    """Runs one conversation turn at a time, with speculation and barge-in."""

    def __init__(
        self,
        stages: Stages,
        emit: Emit,
        *,
        min_partial_chars: int = 8,
    ) -> None:
        if min_partial_chars < 1:
            raise ValueError("min_partial_chars must be at least 1")
        self._stages = stages
        self._emit = emit
        self._min_partial = min_partial_chars
        self._spec_source: str | None = None
        self._spec_task: asyncio.Task[str] | None = None
        self._speech_task: asyncio.Task[None] | None = None
        self.stats = TurnStats()

    async def on_partial(self, text: str) -> None:
        """Start planning early from a partial transcript."""
        if len(text) < self._min_partial:
            return
        if self._spec_source is not None and self._stages.same_intent(text, self._spec_source):
            return
        self._cancel_speculation()
        self._spec_source = text
        self._spec_task = asyncio.create_task(self._stages.think(text))
        self.stats.speculations += 1

    async def handle_final(self, text: str, timeline: Timeline) -> None:
        """Plan from the final transcript and speak the reply until done or interrupted."""
        timeline.mark(MARK_FINAL_STT)
        act = await self._plan(text)
        timeline.mark(MARK_MIND_DONE)
        speech = asyncio.create_task(self._speak(act, timeline))
        self._speech_task = speech
        try:
            await asyncio.wait([speech])
        finally:
            if not speech.done():
                speech.cancel()
            self._speech_task = None

    def interrupt(self) -> bool:
        """Barge-in: stop the reply in progress. Returns True if something was speaking."""
        task = self._speech_task
        if task is None or task.done():
            return False
        task.cancel()
        return True

    async def _plan(self, final_text: str) -> str:
        spec = self._spec_task
        source = self._spec_source
        self._spec_task = None
        self._spec_source = None
        if spec is not None and source is not None and self._stages.same_intent(final_text, source):
            self.stats.hits += 1
            return await spec
        if spec is not None:
            spec.cancel()
            self.stats.misses += 1
        return await self._stages.think(final_text)

    async def _speak(self, act: str, timeline: Timeline) -> None:
        try:
            async for sentence in self._stages.speak(act):
                timeline.mark(MARK_FIRST_SENTENCE)
                async for chunk in self._stages.synthesize(sentence):
                    timeline.mark(MARK_FIRST_AUDIO)
                    await self._emit(chunk)
        except asyncio.CancelledError:
            self.stats.interruptions += 1
            raise

    def _cancel_speculation(self) -> None:
        if self._spec_task is not None:
            self._spec_task.cancel()
        self._spec_task = None
        self._spec_source = None


class Tier(str, Enum):
    ECONOMY = "economy"
    STANDARD = "standard"
    HIGH = "high"


# Best tier first. Thermal or battery pressure moves a device towards the end.
_TIER_ORDER = (Tier.HIGH, Tier.STANDARD, Tier.ECONOMY)


@dataclass(frozen=True)
class DeviceState:
    ram_mb: int
    temp_c: float
    battery_pct: float
    charging: bool = False


@dataclass(frozen=True)
class ProfileLimits:
    """Thresholds for the device profile. Meant to be loaded from a validated config file."""

    economy_max_ram_mb: int = 4096
    standard_max_ram_mb: int = 8192
    hot_temp_c: float = 42.0
    low_battery_pct: float = 15.0


def choose_tier(state: DeviceState, limits: ProfileLimits = ProfileLimits()) -> Tier:
    """Pick the tier from RAM, then step down one tier each for heat and low battery."""
    if state.ram_mb <= limits.economy_max_ram_mb:
        base = Tier.ECONOMY
    elif state.ram_mb <= limits.standard_max_ram_mb:
        base = Tier.STANDARD
    else:
        base = Tier.HIGH
    steps = 0
    if state.temp_c >= limits.hot_temp_c:
        steps += 1
    if not state.charging and state.battery_pct <= limits.low_battery_pct:
        steps += 1
    index = min(_TIER_ORDER.index(base) + steps, len(_TIER_ORDER) - 1)
    return _TIER_ORDER[index]


@dataclass(frozen=True)
class Summary:
    n: int
    median: float
    p90: float
    stdev: float

    @property
    def meets_protocol(self) -> bool:
        return self.n >= MIN_REPETITIONS


def summarize(values: Sequence[float]) -> Summary:
    """Median, p90 and sample standard deviation, as the CLAUDE.md protocol asks."""
    if not values:
        raise ValueError("no values to summarize")
    ordered = sorted(values)
    if len(ordered) == 1:
        p90 = ordered[0]
        stdev = 0.0
    else:
        p90 = statistics.quantiles(ordered, n=10, method="inclusive")[8]
        stdev = statistics.stdev(ordered)
    return Summary(n=len(ordered), median=statistics.median(ordered), p90=p90, stdev=stdev)
