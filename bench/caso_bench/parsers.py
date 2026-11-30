"""Parsers for adb and dumpsys output.

All functions are pure: they take text and return values, so they can be
unit-tested with fixtures. A parser that does not find what it needs raises
ParseError instead of returning a guessed value (CLAUDE.md, rule 1).
"""

from __future__ import annotations

import re
from dataclasses import dataclass


class ParseError(ValueError):
    """Raised when expected output is missing or malformed."""


@dataclass(frozen=True)
class Device:
    serial: str
    state: str
    model: str = ""

    @property
    def is_emulator(self) -> bool:
        return self.serial.startswith("emulator-")

    @property
    def is_physical_ready(self) -> bool:
        return self.state == "device" and not self.is_emulator


def parse_adb_devices(text: str) -> list[Device]:
    """Parse the output of `adb devices -l`."""
    devices: list[Device] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("List of devices") or line.startswith("*"):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        model = ""
        for token in parts[2:]:
            if token.startswith("model:"):
                model = token.split(":", 1)[1]
        devices.append(Device(serial=parts[0], state=parts[1], model=model))
    return devices


_TOTAL_PSS = re.compile(r"^\s*TOTAL(?:\s+PSS)?:?\s+(\d+)", re.MULTILINE)


def parse_meminfo_total_pss_kb(text: str) -> int:
    """Return the TOTAL PSS in kB from `dumpsys meminfo <package>`."""
    match = _TOTAL_PSS.search(text)
    if match is None:
        raise ParseError("TOTAL PSS line not found in dumpsys meminfo output")
    return int(match.group(1))


_LEVEL = re.compile(r"^\s*level:\s*(\d+)\s*$", re.MULTILINE)
_TEMPERATURE = re.compile(r"^\s*temperature:\s*(-?\d+)\s*$", re.MULTILINE)
_POWERED = re.compile(r"^\s*(AC|USB|Wireless|Dock) powered:\s*(true|false)\s*$", re.MULTILINE)


@dataclass(frozen=True)
class BatteryState:
    level_pct: int
    temp_c: float
    powered: bool


def parse_battery(text: str) -> BatteryState:
    """Parse `dumpsys battery`. Temperature is reported in tenths of a degree."""
    level = _LEVEL.search(text)
    temp = _TEMPERATURE.search(text)
    if level is None or temp is None:
        raise ParseError("level or temperature missing in dumpsys battery output")
    powered = any(value == "true" for _, value in _POWERED.findall(text))
    return BatteryState(
        level_pct=int(level.group(1)),
        temp_c=int(temp.group(1)) / 10.0,
        powered=powered,
    )


_MEM_TOTAL = re.compile(r"^MemTotal:\s+(\d+)\s+kB", re.MULTILINE)


def parse_mem_total_kb(proc_meminfo: str) -> int:
    match = _MEM_TOTAL.search(proc_meminfo)
    if match is None:
        raise ParseError("MemTotal missing in /proc/meminfo")
    return int(match.group(1))


def parse_pid(text: str) -> int | None:
    """Return the first PID printed by `pidof`, or None when the app is not running."""
    for token in text.split():
        if token.isdigit():
            return int(token)
    return None


# Lines produced by `logcat -v epoch -s CasoBench:I`, for example:
#   1767139200.123 I/CasoBench( 4242): BENCH end_of_speech turn=3
_MARKER = re.compile(
    r"^(\d+\.\d+)\s+\w/CasoBench\s*\(\s*\d+\):\s+BENCH\s+(\w+)(?:\s+turn=(\d+))?\s*$"
)


@dataclass(frozen=True)
class Marker:
    ts: float
    event: str
    turn: int | None
    raw: str


def parse_marker(line: str) -> Marker | None:
    match = _MARKER.match(line.strip())
    if match is None:
        return None
    turn = int(match.group(3)) if match.group(3) is not None else None
    return Marker(ts=float(match.group(1)), event=match.group(2), turn=turn, raw=line.strip())
