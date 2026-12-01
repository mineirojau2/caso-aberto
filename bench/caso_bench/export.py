"""Reader for the session file exported by the app's bench mode (no adb needed).

Format `caso-bench-session` version 1 (documented in docs/device_lab.md). The
app writes it on the phone; the founder sends it to the PC and runs
`python -m caso_bench import FILE...`. Results from this path are marked
SELF_REPORTED, because the app measures itself (see docs/metrics.md).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .parsers import BatteryState, Marker, ParseError
from .session import Sample, SessionResult, check_start_conditions, pair_latencies

FORMAT = "caso-bench-session"
FORMAT_VERSION = 1


@dataclass
class ImportedSession:
    path: Path
    meta: dict[str, Any]
    result: SessionResult
    problems: list[str] = field(default_factory=list)


def _require(obj: dict[str, Any], key: str, kind: type | tuple[type, ...], where: str) -> Any:
    if key not in obj:
        raise ParseError(f"{where}: missing '{key}'")
    value = obj[key]
    kinds = kind if isinstance(kind, tuple) else (kind,)
    if isinstance(value, bool) and bool not in kinds:
        raise ParseError(f"{where}.{key}: expected {kinds}, got bool")
    if not isinstance(value, kinds):
        raise ParseError(f"{where}.{key}: expected {kinds}, got {type(value).__name__}")
    return value


def parse_export(data: dict[str, Any], path: Path = Path("<memory>")) -> ImportedSession:
    if _require(data, "format", str, "root") != FORMAT:
        raise ParseError(f"{path}: not a {FORMAT} file")
    version = _require(data, "format_version", int, "root")
    if version != FORMAT_VERSION:
        raise ParseError(f"{path}: format_version {version} is not supported (expected {FORMAT_VERSION})")

    app = _require(data, "app", dict, "root")
    device = _require(data, "device", dict, "root")
    scenario = _require(data, "scenario", dict, "root")
    protocol = _require(data, "protocol", dict, "root")
    completed = _require(data, "completed", bool, "root")
    duration_s = float(_require(data, "duration_s", (int, float), "root"))

    raw_samples = _require(data, "samples", list, "root")
    raw_markers = _require(data, "markers", list, "root")

    samples: list[Sample] = []
    for i, s in enumerate(raw_samples):
        where = f"samples[{i}]"
        pss = _require(s, "pss_kb", int, where)
        samples.append(
            Sample(
                t_s=float(_require(s, "t_s", (int, float), where)),
                pid=None,
                pss_kb=pss,
                battery_pct=_require(s, "battery_pct", int, where),
                temp_c=float(_require(s, "temp_c", (int, float), where)),
                powered=_require(s, "charging", bool, where),
            )
        )

    markers: list[Marker] = []
    for i, m in enumerate(raw_markers):
        where = f"markers[{i}]"
        turn = m.get("turn")
        if turn is not None and not isinstance(turn, int):
            raise ParseError(f"{where}.turn: expected int or null")
        markers.append(
            Marker(
                ts=float(_require(m, "t_s", (int, float), where)),
                event=_require(m, "event", str, where),
                turn=turn,
                raw=json.dumps(m, sort_keys=True),
            )
        )

    result = SessionResult(
        samples=samples,
        markers=markers,
        raw_lines=[mk.raw for mk in markers],
        latencies=pair_latencies(markers),
        duration_s=duration_s,
        completed=completed,
    )

    meta: dict[str, Any] = {
        "source": "app_self_report",
        "format_version": version,
        "package": _require(app, "package", str, "app"),
        "app_version_name": _require(app, "version_name", str, "app"),
        "app_version_code": _require(app, "version_code", int, "app"),
        "app_build_type": _require(app, "build_type", str, "app"),
        "commit": _require(app, "git_commit", str, "app"),
        "device_serial": "self-reported",
        "device_model": _require(device, "model", str, "device"),
        "android": _require(device, "android", str, "device"),
        "sdk": str(_require(device, "sdk", int, "device")),
        "chip": _require(device, "chip", str, "device"),
        "ram_gb": float(_require(device, "ram_gb", (int, float), "device")),
        "scenario_id": _require(scenario, "id", str, "scenario"),
        "scenario_sha256": _require(scenario, "sha256", str, "scenario"),
        "started_utc": _require(data, "started_utc", str, "root"),
        "deviations": list(protocol.get("deviations", [])),
    }
    start = protocol.get("battery_start_pct")
    if isinstance(start, int) and not isinstance(start, bool):
        battery = BatteryState(level_pct=start, temp_c=0.0,
                               powered=bool(protocol.get("charging_at_start", False)))
        problems = check_start_conditions(battery, allow_charging=False)
    else:
        problems = ["battery at start not recorded"]
    return ImportedSession(path=path, meta=meta, result=result, problems=problems)


def load_export(path: Path) -> ImportedSession:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ParseError(f"{path}: invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ParseError(f"{path}: top level must be an object")
    return parse_export(data, Path(path))


def check_scenario_hash(imported: ImportedSession, expected_sha256: str) -> None:
    """The app must have played the same script as the bench's scenario file."""
    got = imported.meta["scenario_sha256"]
    if got != expected_sha256:
        raise ParseError(
            f"{imported.path}: scenario hash {got[:12]} does not match bench scenario {expected_sha256[:12]}; "
            "the app build and the bench use different scripts"
        )
