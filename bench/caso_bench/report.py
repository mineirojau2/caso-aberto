"""Raw CSV and Markdown reports (CLAUDE.md, section 9: raw CSV + Markdown summary)."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from .session import SessionResult
from .stats import median, percentile, stdev


def summarize_rep(result: SessionResult) -> dict[str, Any]:
    """Per-repetition metrics. Empty values stay None instead of being guessed."""
    pss = [s.pss_kb for s in result.samples if s.pss_kb is not None]
    latencies = [t.latency_ms for t in result.latencies]
    summary: dict[str, Any] = {
        "completed": result.completed,
        "duration_s": round(result.duration_s, 1),
        "turns_answered": len(latencies),
        "peak_pss_mb": round(max(pss) / 1024.0, 1) if pss else None,
        "max_temp_c": max((s.temp_c for s in result.samples), default=None),
        # Battery level is an integer percent, so the drop has 1 point of resolution.
        "battery_drop_pct": None,
        "latency_median_ms": round(median(latencies), 1) if latencies else None,
        "latency_p90_ms": round(percentile(latencies, 90), 1) if latencies else None,
        "latency_first_third_ms": None,
        "latency_last_third_ms": None,
    }
    if len(result.samples) >= 2:
        summary["battery_drop_pct"] = result.samples[0].battery_pct - result.samples[-1].battery_pct
    if len(latencies) >= 3:
        third = len(latencies) // 3
        summary["latency_first_third_ms"] = round(median(latencies[:third]), 1)
        summary["latency_last_third_ms"] = round(median(latencies[-third:]), 1)
    return summary


def write_rep(rep_dir: Path, result: SessionResult, meta: dict[str, Any]) -> dict[str, Any]:
    rep_dir.mkdir(parents=True, exist_ok=True)
    with (rep_dir / "samples.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["t_s", "pid", "pss_kb", "battery_pct", "temp_c", "powered"])
        for s in result.samples:
            writer.writerow([round(s.t_s, 1), s.pid, s.pss_kb, s.battery_pct, s.temp_c, s.powered])
    with (rep_dir / "latencies.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["turn", "latency_ms"])
        for t in result.latencies:
            writer.writerow([t.turn, round(t.latency_ms, 1)])
    (rep_dir / "markers.log").write_text("\n".join(result.raw_lines) + "\n", encoding="utf-8")
    summary = summarize_rep(result)
    payload = {**meta, "repetition": summary}
    (rep_dir / "meta.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return summary


def _fmt(value: Any) -> str:
    return "n/a" if value is None else str(value)


def write_series(series_dir: Path, meta: dict[str, Any], reps: list[dict[str, Any]]) -> None:
    """Write the series summary: median, p90 and deviation over repetitions."""
    series_dir.mkdir(parents=True, exist_ok=True)
    metrics = ["peak_pss_mb", "battery_drop_pct", "max_temp_c", "latency_median_ms", "latency_p90_ms"]
    if meta.get("source") == "app_self_report":
        status = (
            "**Status: SELF_REPORTED.** The app measured itself (PSS, battery, latency) in bench mode. "
            "Nothing was measured from outside the phone. Not reviewed."
        )
    else:
        status = "**Status:** raw measurement from a physical device. Not reviewed."
    lines = [
        "# Bench series summary",
        "",
        status,
        "",
        f"- Date (UTC): {meta.get('started_utc')}",
        f"- Commit: {meta.get('commit')}",
        f"- Device: {meta.get('device_model')} ({meta.get('device_serial')}), "
        f"{meta.get('ram_gb')} GB RAM, Android {meta.get('android')}, chip {meta.get('chip')}",
        f"- Scenario: {meta.get('scenario_id')} (sha256 {meta.get('scenario_sha256')})",
        f"- Repetitions: {len(reps)}",
        f"- Protocol deviations: {', '.join(meta.get('deviations', [])) or 'none'}",
        "",
        "| Metric | Median | p90 | Stdev | Values |",
        "| --- | --- | --- | --- | --- |",
    ]
    for name in metrics:
        values = [r[name] for r in reps if r.get(name) is not None]
        if not values:
            lines.append(f"| {name} | n/a | n/a | n/a | none |")
            continue
        lines.append(
            f"| {name} | {median(values):.1f} | {percentile(values, 90):.1f} | "
            f"{stdev(values):.1f} | {', '.join(str(v) for v in values)} |"
        )
    lines += [
        "",
        "Model versions: not recorded yet (the app contract does not report them until the spikes).",
        "",
        "Raw data: `rep_*/samples.csv`, `rep_*/latencies.csv`, `rep_*/markers.log`.",
        "",
    ]
    (series_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    (series_dir / "series.json").write_text(
        json.dumps({"meta": meta, "repetitions": reps}, indent=2), encoding="utf-8"
    )
