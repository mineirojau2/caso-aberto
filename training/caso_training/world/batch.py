"""Mass generation run: generate N cases, verify each, report why the others fail.

Usage (from training/):
    uv run python -m caso_training.world.batch --count 10000 --base-seed 0 --out-dir reports

A run below 10,000 cases is labelled SAMPLE in the report and in the file name
(CLAUDE.md rule 1). The report states only what this run measured.
"""

from __future__ import annotations

import argparse
import json
import platform
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from caso_training.world.generator import generate
from caso_training.world.verifier import verify

FULL_RUN_MIN_CASES = 10_000
PASS_TARGET = 0.95


@dataclass
class BatchReport:
    """Totals for one run. Filled by ``run_batch``."""

    count: int
    base_seed: int
    passed: int = 0
    failed_by_code: Counter[str] = field(default_factory=Counter)
    cases_failing_code: Counter[str] = field(default_factory=Counter)
    first_failing_seeds: dict[str, list[int]] = field(default_factory=dict)
    templates: Counter[str] = field(default_factory=Counter)
    seconds: float = 0.0

    @property
    def label(self) -> str:
        return "FULL RUN" if self.count >= FULL_RUN_MIN_CASES else "SAMPLE"

    @property
    def pass_rate(self) -> float:
        return self.passed / self.count if self.count else 0.0


def run_batch(count: int, base_seed: int) -> BatchReport:
    """Generate and verify ``count`` cases starting at ``base_seed``."""
    report = BatchReport(count=count, base_seed=base_seed)
    started = time.perf_counter()
    for seed in range(base_seed, base_seed + count):
        spec = generate(seed)
        report.templates[spec["template"]] += 1
        result = verify(spec)
        if result.ok:
            report.passed += 1
            continue
        for failure in result.failures:
            report.failed_by_code[failure.code] += 1
        for code in result.codes:
            report.cases_failing_code[code] += 1
            seeds = report.first_failing_seeds.setdefault(code, [])
            if len(seeds) < 5:
                seeds.append(seed)
    report.seconds = time.perf_counter() - started
    return report


def to_dict(report: BatchReport) -> dict[str, object]:
    """JSON-serialisable form of a report."""
    return {
        "label": report.label,
        "count": report.count,
        "base_seed": report.base_seed,
        "passed": report.passed,
        "pass_rate": round(report.pass_rate, 6),
        "pass_target": PASS_TARGET,
        "meets_target": report.pass_rate >= PASS_TARGET,
        "templates": dict(report.templates),
        "cases_failing_code": dict(report.cases_failing_code),
        "failure_events_by_code": dict(report.failed_by_code),
        "first_failing_seeds": report.first_failing_seeds,
        "seconds": round(report.seconds, 2),
        "python": platform.python_version(),
    }


def to_markdown(report: BatchReport) -> str:
    """Human-readable summary of a run."""
    data = to_dict(report)
    lines = [
        f"# World batch: {report.label}",
        "",
        f"- Cases generated and verified: {report.count} (seeds {report.base_seed} to "
        f"{report.base_seed + report.count - 1})",
        f"- Passed the verifier: {report.passed} ({report.pass_rate:.2%})",
        f"- Target (CLAUDE.md section 8): {PASS_TARGET:.0%} -> "
        f"{'met' if data['meets_target'] else 'NOT met'}",
        f"- Templates: {dict(report.templates)}",
        f"- Wall time: {report.seconds:.1f} s on Python {data['python']}",
        "",
    ]
    if report.cases_failing_code:
        lines += [
            "## Why cases fail",
            "",
            "| Code | Cases with this failure | Example seeds |",
            "| --- | --- | --- |",
        ]
        for code, n in report.cases_failing_code.most_common():
            seeds = ", ".join(str(s) for s in report.first_failing_seeds[code])
            lines.append(f"| {code} | {n} | {seeds} |")
    else:
        lines += ["No case failed the verifier in this run."]
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--count", type=int, default=FULL_RUN_MIN_CASES)
    parser.add_argument("--base-seed", type=int, default=0)
    parser.add_argument("--out-dir", type=Path, default=Path("reports"))
    args = parser.parse_args(argv)
    report = run_batch(args.count, args.base_seed)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    stem = f"world_batch_{report.count}_{report.label.replace(' ', '_')}"
    (args.out_dir / f"{stem}.json").write_text(
        json.dumps(to_dict(report), indent=2) + "\n", encoding="utf-8"
    )
    (args.out_dir / f"{stem}.md").write_text(to_markdown(report), encoding="utf-8")
    print(to_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
