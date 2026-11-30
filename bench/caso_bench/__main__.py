"""Command line for the device bench.

  python -m caso_bench devices
  python -m caso_bench check  [--serial S]
  python -m caso_bench run    --scenario FILE --repetitions 3 [--serial S]
  python -m caso_bench import FILE [FILE ...]     (session files exported by the app, no adb)

`run` needs the app under test: BENCH_PACKAGE and BENCH_ACTIVITY environment
variables, or --package and --activity. See docs/device_lab.md.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .adb import Adb, AdbError
from .parsers import Device, ParseError, parse_adb_devices, parse_battery, parse_mem_total_kb
from .report import write_rep, write_series
from .export import check_scenario_hash, load_export
from .session import check_start_conditions, run_session

BENCH_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BENCH_DIR.parent
DEFAULT_RESULTS = BENCH_DIR / "results"


class BenchError(RuntimeError):
    """A condition the bench cannot measure under. The message says what to do."""


def log(message: str) -> None:
    stamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{stamp}] {message}", flush=True)


def select_device(adb: Adb, serial: str | None) -> Device:
    devices = parse_adb_devices(adb.run("devices", "-l"))
    if serial:
        for dev in devices:
            if dev.serial == serial:
                if dev.is_emulator:
                    raise BenchError("the given serial is an emulator; measurements need a physical device")
                if dev.state != "device":
                    raise BenchError(f"device {serial} is '{dev.state}'; accept the USB debugging prompt")
                return dev
        raise BenchError(f"device {serial} not listed by adb devices")
    emulators = [d for d in devices if d.is_emulator and d.state == "device"]
    ready = [d for d in devices if d.is_physical_ready]
    unauthorized = [d for d in devices if d.state == "unauthorized"]
    if len(ready) == 1:
        return ready[0]
    if len(ready) > 1:
        names = ", ".join(d.serial for d in ready)
        raise BenchError(f"several physical devices connected ({names}); pass --serial")
    if emulators:
        raise BenchError("only an emulator is connected; measurements need a physical device (CLAUDE.md, rule 1)")
    if unauthorized:
        raise BenchError("device is unauthorized; accept the USB debugging prompt on the phone")
    raise BenchError(
        "no physical Android device found over adb. Connect the phone by USB, enable USB debugging "
        "and accept the prompt on the phone, then run `adb devices` to check it shows 'device'"
    )


def device_profile(adb: Adb, dev: Device) -> dict[str, Any]:
    ram_kb = parse_mem_total_kb(adb.shell("cat /proc/meminfo"))
    chip = adb.getprop("ro.soc.model") or adb.getprop("ro.board.platform")
    return {
        "device_serial": dev.serial,
        "device_model": adb.getprop("ro.product.model") or dev.model,
        "android": adb.getprop("ro.build.version.release"),
        "sdk": adb.getprop("ro.build.version.sdk"),
        "chip": chip or "unknown",
        "ram_gb": round(ram_kb / 1024 / 1024, 1),
    }


def git_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(REPO_DIR), "rev-parse", "--short=12", "HEAD"],
            capture_output=True, text=True, check=True,
        )
        dirty = subprocess.run(
            ["git", "-C", str(REPO_DIR), "status", "--porcelain"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        return out.stdout.strip() + ("-dirty" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-") or "device"


def cmd_devices(args: argparse.Namespace) -> int:
    adb = Adb(adb_bin=args.adb)
    devices = parse_adb_devices(adb.run("devices", "-l"))
    if not devices:
        print("no devices listed by adb")
        return 1
    for dev in devices:
        kind = "emulator" if dev.is_emulator else "physical"
        print(f"{dev.serial}\t{dev.state}\t{kind}\t{dev.model}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    adb = Adb(serial=args.serial, adb_bin=args.adb)
    dev = select_device(adb, args.serial)
    profile = device_profile(adb, dev)
    battery = parse_battery(adb.shell("dumpsys battery"))
    print(json.dumps({**profile, "battery_pct": battery.level_pct, "temp_c": battery.temp_c,
                      "charging": battery.powered}, indent=2))
    problems = check_start_conditions(battery, allow_charging=False)
    for problem in problems:
        print(f"protocol: {problem}")
    return 0 if not problems else 3


def load_scenario(path: Path) -> tuple[dict[str, Any], str]:
    raw = path.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    for key in ("id", "duration_s", "turns"):
        if key not in data:
            raise BenchError(f"scenario {path} has no '{key}'")
    return data, hashlib.sha256(raw).hexdigest()


def cmd_run(args: argparse.Namespace) -> int:
    package = args.package or os.environ.get("BENCH_PACKAGE", "")
    activity = args.activity or os.environ.get("BENCH_ACTIVITY", "")
    if not package or not activity:
        raise BenchError("set BENCH_PACKAGE and BENCH_ACTIVITY (or --package and --activity) for the app under test")
    component = f"{package}/{activity}" if activity.startswith(".") else activity
    scenario, scenario_sha = load_scenario(Path(args.scenario))

    adb = Adb(serial=args.serial, adb_bin=args.adb)
    dev = select_device(adb, args.serial)
    adb = Adb(serial=dev.serial, adb_bin=args.adb)
    profile = device_profile(adb, dev)
    started = datetime.now(timezone.utc)
    stamp = started.strftime("%Y%m%dT%H%M%SZ")
    series_dir = Path(args.out) / f"{stamp}_{slug(profile['device_model'])}_{slug(scenario['id'])}"
    meta: dict[str, Any] = {
        **profile,
        "started_utc": started.isoformat(timespec="seconds"),
        "commit": git_commit(),
        "package": package,
        "component": component,
        "scenario_id": scenario["id"],
        "scenario_sha256": scenario_sha,
        "deviations": [],
    }
    log(f"device {dev.serial} ({profile['device_model']}, {profile['ram_gb']} GB, Android {profile['android']})")

    if args.rest_minutes > 0:
        log(f"resting {args.rest_minutes} min before the series (CLAUDE.md, section 9)")
        time.sleep(args.rest_minutes * 60)

    reps: list[dict[str, Any]] = []
    for rep in range(1, args.repetitions + 1):
        battery = parse_battery(adb.shell("dumpsys battery"))
        problems = check_start_conditions(battery, allow_charging=args.allow_charging)
        if problems:
            if not args.ignore_protocol:
                raise BenchError("start conditions not met: " + "; ".join(problems)
                                 + ". Fix them, or pass --ignore-protocol for a dry run (marked as deviation)")
            meta["deviations"].append(f"rep{rep}: " + "; ".join(problems))
            log("WARNING ignoring protocol: " + "; ".join(problems))
        log(f"repetition {rep}/{args.repetitions}: starting at battery {battery.level_pct}%")
        result = run_session(
            adb,
            package=package,
            component=component,
            scenario_id=scenario["id"],
            duration_s=float(args.duration_s or scenario["duration_s"]),
            sample_interval_s=args.sample_interval_s,
            log=log,
        )
        if not result.samples:
            raise ParseError("no samples were collected")
        summary = write_rep(series_dir / f"rep_{rep:02d}", result, meta)
        log(f"repetition {rep} done: {json.dumps(summary)}")
        reps.append(summary)
        if not result.completed:
            log("WARNING: the app did not log session_done; the session ended on the time limit")

    write_series(series_dir, meta, reps)
    log(f"results written to {series_dir}")
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    scenario_path = Path(args.scenario)
    _, scenario_sha = load_scenario(scenario_path)
    sessions = [load_export(Path(f)) for f in args.files]
    for imported in sessions:
        check_scenario_hash(imported, scenario_sha)
        for problem in imported.problems:
            log(f"WARNING {imported.path.name}: {problem}")
    models = {(s.meta["device_model"], s.meta["commit"]) for s in sessions}
    if len(models) > 1:
        raise BenchError(f"files come from different devices or builds: {sorted(models)}")
    first = sessions[0].meta
    started = datetime.now(timezone.utc)
    stamp = started.strftime("%Y%m%dT%H%M%SZ")
    series_dir = Path(args.out) / (
        f"{stamp}_{slug(first['device_model'])}_{slug(first['scenario_id'])}_SELF_REPORTED"
    )
    reps: list[dict[str, Any]] = []
    meta: dict[str, Any] = {
        **first,
        "imported_utc": started.isoformat(timespec="seconds"),
        "files": [s.path.name for s in sessions],
        "deviations": sorted({d for s in sessions for d in s.meta["deviations"]}
                             | {p for s in sessions for p in s.problems}),
    }
    for number, imported in enumerate(sessions, start=1):
        summary = write_rep(series_dir / f"rep_{number:02d}", imported.result, {**imported.meta,
                            "deviations": meta["deviations"]})
        log(f"imported {imported.path.name}: {json.dumps(summary)}")
        reps.append(summary)
    write_series(series_dir, meta, reps)
    log(f"results written to {series_dir}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="caso_bench", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--adb", default=os.environ.get("ADB", "adb"), help="adb binary (default: $ADB or adb)")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("devices", help="list devices seen by adb")

    p_check = sub.add_parser("check", help="show device profile and protocol start conditions")
    p_check.add_argument("--serial")

    p_import = sub.add_parser("import", help="summarize session files exported by the app (no adb)")
    p_import.add_argument("files", nargs="+", help="caso-bench-session JSON files, one per repetition")
    p_import.add_argument("--scenario", default=str(BENCH_DIR / "scenarios" / "standard_session_v1.json"))
    p_import.add_argument("--out", default=str(DEFAULT_RESULTS))

    p_run = sub.add_parser("run", help="run the standard session on a physical device")
    p_run.add_argument("--serial")
    p_run.add_argument("--scenario", default=str(BENCH_DIR / "scenarios" / "standard_session_v1.json"))
    p_run.add_argument("--repetitions", type=int, default=3)
    p_run.add_argument("--package", help="app package (or BENCH_PACKAGE)")
    p_run.add_argument("--activity", help="activity, e.g. .MainActivity (or BENCH_ACTIVITY)")
    p_run.add_argument("--out", default=str(DEFAULT_RESULTS))
    p_run.add_argument("--rest-minutes", type=float, default=10.0)
    p_run.add_argument("--duration-s", type=float, default=None, help="override scenario duration (dry runs only)")
    p_run.add_argument("--sample-interval-s", type=float, default=10.0)
    p_run.add_argument("--allow-charging", action="store_true")
    p_run.add_argument("--ignore-protocol", action="store_true",
                       help="run even if start conditions fail; the run is recorded as a deviation")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handlers = {"devices": cmd_devices, "check": cmd_check, "run": cmd_run, "import": cmd_import}
    try:
        return handlers[args.command](args)
    except (BenchError, AdbError, ParseError, OSError, json.JSONDecodeError) as exc:
        print(f"bench error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
