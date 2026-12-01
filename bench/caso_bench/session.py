"""Standard session runner: one repetition of the fixed 30-minute scenario.

Contract with the app under test (documented in docs/device_lab.md):
  * the app is started with the extra `caso_bench` (boolean) and `scenario_id` (string);
  * in bench mode it plays the script in bench/scenarios/ and logs markers with
    tag `CasoBench` at level I, using the text `BENCH <event> [turn=N]`:
      session_start, end_of_speech (turn=N), first_audio (turn=N), session_done.
"""

from __future__ import annotations

import subprocess
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from .adb import Adb
from .parsers import (
    BatteryState,
    Marker,
    ParseError,
    parse_battery,
    parse_marker,
    parse_meminfo_total_pss_kb,
    parse_pid,
)


@dataclass(frozen=True)
class Sample:
    t_s: float
    pid: int | None
    pss_kb: int | None
    battery_pct: int
    temp_c: float
    powered: bool


@dataclass(frozen=True)
class TurnLatency:
    turn: int
    latency_ms: float


@dataclass
class SessionResult:
    samples: list[Sample] = field(default_factory=list)
    markers: list[Marker] = field(default_factory=list)
    raw_lines: list[str] = field(default_factory=list)
    latencies: list[TurnLatency] = field(default_factory=list)
    duration_s: float = 0.0
    completed: bool = False


def pair_latencies(markers: list[Marker]) -> list[TurnLatency]:
    """Latency per turn: first `first_audio` minus the `end_of_speech` of the same turn."""
    pending: dict[int, float] = {}
    out: list[TurnLatency] = []
    for marker in sorted(markers, key=lambda m: m.ts):
        if marker.turn is None:
            continue
        if marker.event == "end_of_speech":
            pending[marker.turn] = marker.ts
        elif marker.event == "first_audio" and marker.turn in pending:
            started = pending.pop(marker.turn)
            out.append(TurnLatency(turn=marker.turn, latency_ms=(marker.ts - started) * 1000.0))
    return out


class LogcatStream:
    """Collects BENCH markers from `adb logcat` in a background thread."""

    def __init__(self, adb: Adb) -> None:
        self._adb = adb
        self._proc: subprocess.Popen[str] | None = None
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self.markers: list[Marker] = []
        self.raw_lines: list[str] = []

    def start(self) -> None:
        self._adb.run("logcat", "-c")
        self._proc = subprocess.Popen(
            self._adb.base_cmd() + ["logcat", "-v", "epoch", "-s", "CasoBench:I"],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        self._thread = threading.Thread(target=self._read, daemon=True)
        self._thread.start()

    def _read(self) -> None:
        assert self._proc is not None and self._proc.stdout is not None
        for line in self._proc.stdout:
            marker = parse_marker(line)
            with self._lock:
                self.raw_lines.append(line.rstrip("\n"))
                if marker is not None:
                    self.markers.append(marker)

    def has_event(self, event: str) -> bool:
        with self._lock:
            return any(m.event == event for m in self.markers)

    def stop(self) -> None:
        if self._proc is not None:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self._proc.kill()
        if self._thread is not None:
            self._thread.join(timeout=10)


def read_sample(adb: Adb, package: str, t_s: float) -> Sample:
    battery = parse_battery(adb.shell("dumpsys battery"))
    pid = parse_pid(adb.shell(f"pidof {package}") or "")
    pss_kb: int | None = None
    if pid is not None:
        pss_kb = parse_meminfo_total_pss_kb(adb.shell(f"dumpsys meminfo {package}"))
    return Sample(
        t_s=t_s,
        pid=pid,
        pss_kb=pss_kb,
        battery_pct=battery.level_pct,
        temp_c=battery.temp_c,
        powered=battery.powered,
    )


def check_start_conditions(battery: BatteryState, *, allow_charging: bool) -> list[str]:
    """Return the protocol violations at the start of a series (CLAUDE.md, section 9)."""
    problems: list[str] = []
    if not 80 <= battery.level_pct <= 90:
        problems.append(f"battery is {battery.level_pct}%, protocol needs 80 to 90%")
    if battery.powered and not allow_charging:
        problems.append("device is charging; unplug it for battery measurements")
    return problems


def run_session(
    adb: Adb,
    *,
    package: str,
    component: str,
    scenario_id: str,
    duration_s: float,
    sample_interval_s: float,
    log,
) -> SessionResult:
    """Run one 30-minute repetition and return the raw samples and markers."""
    result = SessionResult()
    adb.shell(f"am force-stop {package}")
    stream = LogcatStream(adb)
    stream.start()
    try:
        start_out = adb.shell(
            f"am start -W -n {component} --ez caso_bench true --es scenario_id {scenario_id}"
        )
        if "Error" in start_out:
            raise RuntimeError(f"am start failed: {start_out.strip()}")
        log(f"app started: {component}")
        started = time.monotonic()
        while True:
            elapsed = time.monotonic() - started
            if elapsed >= duration_s or stream.has_event("session_done"):
                break
            tick = time.monotonic()
            sample = read_sample(adb, package, elapsed)
            result.samples.append(sample)
            if sample.pid is None:
                raise RuntimeError(f"{package} is not running at t={elapsed:.0f} s (crash?)")
            log(
                f"t={elapsed:7.1f}s pss={sample.pss_kb} kB "
                f"battery={sample.battery_pct}% temp={sample.temp_c:.1f} C"
            )
            time.sleep(max(0.0, sample_interval_s - (time.monotonic() - tick)))
        result.duration_s = time.monotonic() - started
        result.completed = stream.has_event("session_done")
    finally:
        stream.stop()
        adb.shell(f"am force-stop {package}")
        result.markers = list(stream.markers)
        result.raw_lines = list(stream.raw_lines)
    result.latencies = pair_latencies(result.markers)
    return result


def require_samples(result: SessionResult) -> None:
    if not result.samples:
        raise ParseError("no samples were collected")
