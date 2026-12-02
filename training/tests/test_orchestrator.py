"""Unit tests for the Phase 8 streaming orchestrator reference (fakes only, no hardware)."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

import pytest

from caso_training.orchestrator import (
    MARK_FIRST_AUDIO,
    MARK_FIRST_SENTENCE,
    MARK_FINAL_STT,
    MARK_MIND_DONE,
    DeviceState,
    Orchestrator,
    ProfileLimits,
    Stages,
    Timeline,
    Tier,
    TurnStats,
    choose_tier,
    normalize,
    summarize,
)


class FakeThink:
    def __init__(self, delay: float = 0.0) -> None:
        self.delay = delay
        self.calls: list[str] = []

    async def __call__(self, text: str) -> str:
        self.calls.append(text)
        await asyncio.sleep(self.delay)
        return f"act:{text}"


async def fake_speak(act: str) -> AsyncIterator[str]:
    for part in act.split(" "):
        yield part


async def fake_synthesize(sentence: str) -> AsyncIterator[bytes]:
    yield sentence.encode()
    yield (sentence + "!").encode()


def make_orchestrator(
    think: FakeThink, emitted: list[bytes], speak_delay: float = 0.0
) -> Orchestrator:
    async def speak(act: str) -> AsyncIterator[str]:
        for part in act.split(" "):
            await asyncio.sleep(speak_delay)
            yield part

    async def emit(chunk: bytes) -> None:
        emitted.append(chunk)

    return Orchestrator(Stages(think=think, speak=speak, synthesize=fake_synthesize), emit)


def test_normalize_ignores_case_and_punctuation() -> None:
    assert normalize("Onde está o  corpo?") == "onde está o corpo"


def test_timeline_first_mark_wins_and_elapsed_needs_both_marks() -> None:
    ticks = iter([1.0, 2.0, 5.0])
    timeline = Timeline(clock=lambda: next(ticks))
    timeline.mark("a")
    timeline.mark("a")  # second call keeps the first time
    timeline.mark("b")
    assert timeline.elapsed_ms("a", "b") == pytest.approx(1000.0)
    assert timeline.elapsed_ms("a", "missing") is None


def test_turn_without_partial_streams_audio_and_marks_stages() -> None:
    async def run() -> tuple[list[bytes], Timeline, Orchestrator]:
        emitted: list[bytes] = []
        think = FakeThink()
        orch = make_orchestrator(think, emitted)
        timeline = Timeline()
        await orch.handle_final("onde está o corpo", timeline)
        return emitted, timeline, orch

    emitted, timeline, orch = asyncio.run(run())
    assert emitted[0] == b"act:onde"
    assert len(emitted) == 2 * 4  # 4 words, 2 chunks each
    for mark in (MARK_FINAL_STT, MARK_MIND_DONE, MARK_FIRST_SENTENCE, MARK_FIRST_AUDIO):
        assert mark in timeline.marks
    assert orch.stats.misses == 0 and orch.stats.hits == 0


def test_speculation_hit_reuses_partial_plan() -> None:
    async def run() -> tuple[FakeThink, Orchestrator]:
        emitted: list[bytes] = []
        think = FakeThink(delay=0.01)
        orch = make_orchestrator(think, emitted)
        await orch.on_partial("onde está o corpo")
        await asyncio.sleep(0.02)
        await orch.handle_final("Onde está o corpo?", Timeline())
        return think, orch

    think, orch = asyncio.run(run())
    assert think.calls == ["onde está o corpo"]  # planned once, not twice
    assert orch.stats.speculations == 1
    assert orch.stats.hits == 1
    assert orch.stats.misses == 0


def test_speculation_miss_cancels_and_replans() -> None:
    async def run() -> tuple[FakeThink, Orchestrator, list[bytes]]:
        emitted: list[bytes] = []
        think = FakeThink(delay=0.05)
        orch = make_orchestrator(think, emitted)
        await orch.on_partial("onde está o corpo")
        await asyncio.sleep(0)  # let the speculative call start before the final arrives
        await orch.handle_final("quem matou o mordomo", Timeline())
        return think, orch, emitted

    think, orch, emitted = asyncio.run(run())
    assert think.calls == ["onde está o corpo", "quem matou o mordomo"]
    assert orch.stats.misses == 1
    assert orch.stats.hits == 0
    assert emitted[0] == b"act:quem"


def test_short_partial_does_not_speculate() -> None:
    async def run() -> TurnStats:
        orch = make_orchestrator(FakeThink(), [])
        await orch.on_partial("onde")
        return orch.stats

    assert asyncio.run(run()).speculations == 0


def test_barge_in_stops_speech_and_counts_interruption() -> None:
    async def run() -> tuple[list[bytes], bool, Orchestrator]:
        emitted: list[bytes] = []
        orch = make_orchestrator(FakeThink(), emitted, speak_delay=0.02)
        turn = asyncio.create_task(orch.handle_final("uma resposta bem longa aqui", Timeline()))
        await asyncio.sleep(0.05)
        interrupted = orch.interrupt()
        await turn
        return emitted, interrupted, orch

    emitted, interrupted, orch = asyncio.run(run())
    assert interrupted is True
    assert orch.stats.interruptions == 1
    assert len(emitted) < 2 * 5  # stopped before all 5 words were spoken


def test_interrupt_with_nothing_speaking_returns_false() -> None:
    orch = make_orchestrator(FakeThink(), [])
    assert orch.interrupt() is False


def test_min_partial_chars_must_be_positive() -> None:
    with pytest.raises(ValueError):
        Orchestrator(
            Stages(think=FakeThink(), speak=fake_speak, synthesize=fake_synthesize),
            lambda _chunk: asyncio.sleep(0),
            min_partial_chars=0,
        )


@pytest.mark.parametrize(
    ("state", "expected"),
    [
        (DeviceState(ram_mb=4096, temp_c=30.0, battery_pct=80.0), Tier.ECONOMY),
        (DeviceState(ram_mb=8192, temp_c=30.0, battery_pct=80.0), Tier.STANDARD),
        (DeviceState(ram_mb=12288, temp_c=30.0, battery_pct=80.0), Tier.HIGH),
        # Heat steps the tier down once.
        (DeviceState(ram_mb=12288, temp_c=43.0, battery_pct=80.0), Tier.STANDARD),
        # Low battery on unplugged device steps down once; charging does not.
        (DeviceState(ram_mb=12288, temp_c=30.0, battery_pct=10.0), Tier.STANDARD),
        (DeviceState(ram_mb=12288, temp_c=30.0, battery_pct=10.0, charging=True), Tier.HIGH),
        # Both pressures together, and the floor is ECONOMY.
        (DeviceState(ram_mb=4096, temp_c=50.0, battery_pct=5.0), Tier.ECONOMY),
    ],
)
def test_choose_tier(state: DeviceState, expected: Tier) -> None:
    assert choose_tier(state, ProfileLimits()) is expected


def test_summarize_reports_median_p90_and_stdev() -> None:
    summary = summarize([100.0, 200.0, 300.0, 400.0, 500.0])
    assert summary.n == 5
    assert summary.median == 300.0
    assert summary.p90 == pytest.approx(460.0)
    assert summary.stdev == pytest.approx(158.1138830084)
    assert summary.meets_protocol


def test_summarize_single_value_and_protocol_minimum() -> None:
    summary = summarize([123.0])
    assert summary.p90 == 123.0
    assert summary.stdev == 0.0
    assert not summary.meets_protocol


def test_summarize_rejects_empty_input() -> None:
    with pytest.raises(ValueError):
        summarize([])
