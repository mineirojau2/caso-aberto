"""Read-only comparison of per-reply checks for the same fixed sample.

Inputs are the per-pair ``checks_*.jsonl`` files written by the evaluation run, plus
``sample_ids.jsonl`` that fixes the sample. Nothing here loads a model or runs generation:
it only reads the files, checks that every system answered the same pairs, and writes the
side-by-side table. All outputs are marked SYNTHETIC because the data is teacher-generated.
"""

from __future__ import annotations

import csv
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SAMPLE_SIZE = 200
SAMPLE_FILE = "sample_ids.jsonl"
OUTPUT_TAG = "SYNTHETIC"

# Boolean checks, in the order used by the evaluation run (eval_sft_validation.py).
CHECK_KEYS: tuple[str, ...] = (
    "empty",
    "truncated",
    "room_mismatch",
    "time_mismatch",
    "detective_tu_voce",
    "vocative_senhor",
    "addr_o_senhor_info",
    "duplicate_lines",
    "over_60_words_info",
    "over_3_sentences_info",
)

# key -> (column label, checks file inside the eval folder)
SYSTEMS: tuple[tuple[str, str, str], ...] = (
    ("sft", "SFT combinado (época 2)", "checks_trained.jsonl"),
    ("general", "Modelo geral, mesmo tamanho", "checks_base.jsonl"),
    ("boca_v0", "Boca v0", "checks_boca_v0.jsonl"),
    ("gpu_full", "SFT v0 GPU full (época 2)", "checks_gpu_full.jsonl"),
)
REQUIRED_SYSTEMS: tuple[str, ...] = ("sft", "general")


class CompareError(ValueError):
    """An input is missing, malformed, or does not match the fixed sample."""


@dataclass(frozen=True)
class InputStatus:
    key: str
    label: str
    ok: bool
    detail: str


@dataclass(frozen=True)
class SystemRates:
    key: str
    label: str
    n: int
    counts: Mapping[str, int]
    mean_words: float


@dataclass(frozen=True)
class Comparison:
    sample_size: int
    systems: Sequence[SystemRates]
    missing: Sequence[str] = field(default_factory=list)

    def rows(self) -> list[list[str]]:
        """Table body: one row per check, one column per system present, plus mean words."""
        present = {s.key: s for s in self.systems}
        header_row: list[str] = []
        for key, label, _ in SYSTEMS:
            if key in present:
                header_row.append(label)
        out: list[list[str]] = []
        for check in CHECK_KEYS:
            cells = []
            for key, _, _ in SYSTEMS:
                if key not in present:
                    cells.append("não gerado")
                    continue
                s = present[key]
                cells.append(f"{s.counts[check]} ({100 * s.counts[check] / s.n:.1f}%)")
            out.append([check, *cells])
        mean = ["mean_words"]
        for key, _, _ in SYSTEMS:
            mean.append("não gerado" if key not in present else f"{present[key].mean_words:.1f}")
        out.append(mean)
        return out


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for lineno, line in enumerate(f, start=1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise CompareError(f"{path.name}: linha {lineno} não é JSON") from exc
            if not isinstance(value, dict):
                raise CompareError(f"{path.name}: linha {lineno} não é um objeto")
            rows.append(value)
    return rows


def load_sample_ids(eval_dir: Path) -> list[str]:
    path = eval_dir / SAMPLE_FILE
    if not path.is_file():
        raise CompareError(f"falta {SAMPLE_FILE} em {eval_dir}")
    ids = [str(r["pair_id"]) for r in read_jsonl(path)]
    if len(ids) != SAMPLE_SIZE or len(set(ids)) != SAMPLE_SIZE:
        raise CompareError(
            f"a amostra deve ter {SAMPLE_SIZE} pares distintos, achei {len(ids)} ({len(set(ids))} distintos)"
        )
    return ids


def load_checks(path: Path, sample_ids: Sequence[str]) -> list[dict[str, Any]]:
    """Checks for exactly the fixed sample: no missing, extra, or duplicated pair."""
    rows = read_jsonl(path)
    ids = [str(r.get("pair_id")) for r in rows]
    if len(ids) != len(set(ids)):
        raise CompareError(f"{path.name}: pares repetidos")
    if set(ids) != set(sample_ids):
        missing = len(set(sample_ids) - set(ids))
        extra = len(set(ids) - set(sample_ids))
        raise CompareError(
            f"{path.name}: não bate com a amostra ({missing} faltando, {extra} a mais)"
        )
    for r in rows:
        for key in CHECK_KEYS:
            if not isinstance(r.get(key), bool):
                raise CompareError(
                    f"{path.name}: campo {key} ausente ou não booleano no par {r.get('pair_id')}"
                )
        if not isinstance(r.get("words"), int):
            raise CompareError(f"{path.name}: campo words ausente no par {r.get('pair_id')}")
    return rows


def summarize(key: str, label: str, rows: Sequence[Mapping[str, Any]]) -> SystemRates:
    n = len(rows)
    counts = {check: sum(1 for r in rows if r[check] is True) for check in CHECK_KEYS}
    mean_words = sum(int(r["words"]) for r in rows) / n
    return SystemRates(key=key, label=label, n=n, counts=counts, mean_words=round(mean_words, 1))


def inspect_inputs(eval_dir: Path) -> list[InputStatus]:
    """Read-only check of what is in place before any Start. Never raises for a bad file."""
    statuses: list[InputStatus] = []
    try:
        ids = load_sample_ids(eval_dir)
        statuses.append(
            InputStatus(
                "sample", f"Amostra fixa ({SAMPLE_FILE})", True, f"{len(ids)} pares distintos"
            )
        )
    except (CompareError, OSError, KeyError) as exc:
        statuses.append(InputStatus("sample", f"Amostra fixa ({SAMPLE_FILE})", False, str(exc)))
        return statuses
    for key, label, filename in SYSTEMS:
        path = eval_dir / filename
        if not path.is_file():
            statuses.append(InputStatus(key, label, False, f"não encontrado: {filename}"))
            continue
        try:
            load_checks(path, ids)
            statuses.append(
                InputStatus(
                    key, label, True, f"{filename}: {SAMPLE_SIZE} pares, batem com a amostra"
                )
            )
        except (CompareError, OSError) as exc:
            statuses.append(InputStatus(key, label, False, str(exc)))
    return statuses


def build_comparison(eval_dir: Path) -> Comparison:
    """Build the comparison. Requires the SFT and the general model; Boca v0 is optional."""
    ids = load_sample_ids(eval_dir)
    systems: list[SystemRates] = []
    missing: list[str] = []
    for key, label, filename in SYSTEMS:
        path = eval_dir / filename
        if not path.is_file():
            if key in REQUIRED_SYSTEMS:
                raise CompareError(f"falta {filename}")
            missing.append(key)
            continue
        systems.append(summarize(key, label, load_checks(path, ids)))
    return Comparison(sample_size=len(ids), systems=systems, missing=missing)


def write_outputs(comparison: Comparison, out_dir: Path) -> list[Path]:
    """Write comparacao CSV, Markdown and JSON into out_dir (created if needed)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    # Column order follows SYSTEMS; a system not generated yet gets a "não gerado" column.
    present = {s.key for s in comparison.systems}
    headers = ["checagem", *[label for _, label, _ in SYSTEMS]]
    table = comparison.rows()

    csv_path = out_dir / f"comparacao_{OUTPUT_TAG}_v0.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(table)

    md_path = out_dir / f"comparacao_{OUTPUT_TAG}_v0.md"
    lines = [
        f"# Comparação {OUTPUT_TAG} v0",
        "",
        f"Amostra fixa: {comparison.sample_size} pares (seed 20261203, `{SAMPLE_FILE}`). Dados gerados pelo professor: `{OUTPUT_TAG}`.",
        "",
        "| " + " | ".join(headers) + " |",
        "|" + "---|" * len(headers),
    ]
    lines += ["| " + " | ".join(row) + " |" for row in table]
    if comparison.missing:
        lines += [
            "",
            "Não gerado ainda: "
            + ", ".join(comparison.missing)
            + ". Coluna marcada como 'não gerado'.",
        ]
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    json_path = out_dir / f"comparacao_{OUTPUT_TAG}_v0.json"
    payload = {
        "tag": OUTPUT_TAG,
        "sample_size": comparison.sample_size,
        "systems_present": sorted(present),
        "systems_missing": list(comparison.missing),
        "rates": {
            s.key: {"n": s.n, "counts": dict(s.counts), "mean_words": s.mean_words}
            for s in comparison.systems
        },
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return [csv_path, md_path, json_path]
