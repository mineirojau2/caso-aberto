"""Rules and file layout of the voice recorder (Phase 2, tools/recorder).

Layout under a dataset root (git-ignored; the CLI creates it)::

    <root>/volunteers/V001.json      consent record and self-declared metadata (no name)
    <root>/audio/V001/Q001.wav       one 16-bit mono WAV per volunteer and question
    <root>/manifest.csv              one row per utterance, read by caso_training.stt.evaluate

Consent is required before any audio is imported or recorded. The consent text is
versioned and hashed, so a later change of text needs a new version. The volunteer is
identified only by a code. The founder keeps the signed form outside the repository.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import wave
from array import array
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CONSENT_VERSION = "1"
CONSENT_TEXT_PT_BR = """Termo de consentimento para gravação de voz (versão 1)

Você está sendo convidado a ler em voz alta perguntas em português, para testar o
reconhecimento de fala do projeto Caso Aberto.

- Sua gravação será usada apenas para medir a qualidade do reconhecimento de fala.
- Os arquivos ficam no computador do projeto. Não serão publicados nem vendidos.
- Você não informa seu nome. Usamos apenas um código.
- Você pode parar a qualquer momento e pedir a exclusão das suas gravações.
- Pode não responder as perguntas sobre sua região ou idade. Nesses casos, escolha "não informado".

Para continuar, digite ACEITO.
"""

TARGET_SAMPLE_RATE = 16000
MIN_DURATION_S = 0.5
SILENT_PEAK_DBFS = -50.0
CLIPPING_PEAK_DBFS = -0.1

ACCENT_REGIONS: tuple[str, ...] = (
    "norte",
    "nordeste",
    "centro-oeste",
    "sudeste",
    "sul",
    "outro",
    "nao_informado",
)
NOISE_PROFILES: tuple[str, ...] = (
    "silencioso",
    "ambiente_leve",
    "rua_transito",
    "casa_tv_musica",
    "outro",
)
DEVICES: tuple[str, ...] = ("celular", "microfone_usb_pc", "headset", "outro")
AGE_RANGES: tuple[str, ...] = ("18-29", "30-44", "45-59", "60+", "nao_informado")

MANIFEST_FIELDS: tuple[str, ...] = (
    "utt_id",
    "volunteer",
    "prompt_id",
    "reference",
    "wav",
    "duration_s",
    "sample_rate",
    "peak_dbfs",
    "rms_dbfs",
    "accent_region",
    "noise_profile",
    "device",
    "age_range",
    "consent_version",
    "split",
    "problems",
)


class RecorderError(Exception):
    """A rule of the recorder was broken (missing consent, bad file, unknown value)."""


def consent_text_sha256() -> str:
    return hashlib.sha256(CONSENT_TEXT_PT_BR.encode("utf-8")).hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_script(path: Path) -> dict[int, dict[str, Any]]:
    """Map prompt number (from ``Q001``) to the script item."""
    document = json.loads(path.read_text(encoding="utf-8"))
    items: dict[int, dict[str, Any]] = {}
    for item in document["items"]:
        items[int(item["id"][1:])] = item
    return items


def prompt_id(number: int) -> str:
    return f"Q{number:03d}"


def _volunteer_path(root: Path, code: str) -> Path:
    return root / "volunteers" / f"{code}.json"


def next_volunteer_code(root: Path) -> str:
    existing = (
        sorted((root / "volunteers").glob("V*.json")) if (root / "volunteers").exists() else []
    )
    return f"V{len(existing) + 1:03d}"


def check_choice(field_name: str, value: str, allowed: tuple[str, ...]) -> str:
    if value not in allowed:
        raise RecorderError(f"{field_name} must be one of {', '.join(allowed)}, got {value!r}")
    return value


def register_volunteer(
    root: Path,
    *,
    accepted_text: str,
    accent_region: str,
    noise_profile: str,
    device: str,
    age_range: str = "nao_informado",
    notes: str = "",
    code: str | None = None,
) -> dict[str, Any]:
    """Create the volunteer file after the consent word was given. Returns the record."""
    if accepted_text.strip().upper() != "ACEITO":
        raise RecorderError("consent not given: the volunteer must type ACEITO")
    record: dict[str, Any] = {
        "code": code or next_volunteer_code(root),
        "consent_version": CONSENT_VERSION,
        "consent_text_sha256": consent_text_sha256(),
        "consented_at": utc_now(),
        "withdrawn_at": None,
        "accent_region": check_choice("accent_region", accent_region, ACCENT_REGIONS),
        "noise_profile": check_choice("noise_profile", noise_profile, NOISE_PROFILES),
        "device": check_choice("device", device, DEVICES),
        "age_range": check_choice("age_range", age_range, AGE_RANGES),
        "notes": notes,
    }
    path = _volunteer_path(root, record["code"])
    if path.exists():
        raise RecorderError(f"volunteer {record['code']} already exists")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return record


def load_volunteer(root: Path, code: str) -> dict[str, Any]:
    path = _volunteer_path(root, code)
    if not path.exists():
        raise RecorderError(f"unknown volunteer {code}")
    loaded: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return loaded


def require_consent(volunteer: dict[str, Any]) -> None:
    if volunteer.get("consent_version") != CONSENT_VERSION:
        raise RecorderError("consent version does not match the current text: ask again")
    if volunteer.get("consent_text_sha256") != consent_text_sha256():
        raise RecorderError("consent text changed since it was given: ask again")
    if volunteer.get("withdrawn_at"):
        raise RecorderError("this volunteer withdrew consent: no new audio")


@dataclass(frozen=True)
class WavInfo:
    sample_rate: int
    channels: int
    sample_width: int
    duration_s: float
    peak_dbfs: float
    rms_dbfs: float
    problems: list[str] = field(default_factory=list)


def _dbfs(linear: float) -> float:
    return -math.inf if linear <= 0 else 20.0 * math.log10(linear / 32768.0)


def inspect_wav(path: Path) -> WavInfo:
    """Read a WAV file and list the problems that make it unfit for the test set."""
    with wave.open(str(path), "rb") as wav:
        sample_rate = wav.getframerate()
        channels = wav.getnchannels()
        sample_width = wav.getsampwidth()
        frames = wav.getnframes()
        raw = wav.readframes(frames)
    problems: list[str] = []
    if sample_width != 2:
        problems.append("not 16-bit")
    if channels != 1:
        problems.append("not mono")
    if sample_rate != TARGET_SAMPLE_RATE:
        problems.append(f"sample rate {sample_rate}, expected {TARGET_SAMPLE_RATE}")
    duration = frames / sample_rate if sample_rate else 0.0
    if duration < MIN_DURATION_S:
        problems.append("shorter than 0.5 s")
    peak = 0.0
    mean_square = 0.0
    if sample_width == 2 and raw:
        samples = array("h")
        samples.frombytes(raw[: len(raw) - len(raw) % 2])
        peak = float(max(abs(s) for s in samples))
        mean_square = sum(float(s) * s for s in samples) / len(samples)
    peak_db = _dbfs(peak)
    rms_db = _dbfs(math.sqrt(mean_square))
    if peak_db < SILENT_PEAK_DBFS:
        problems.append("silent or nearly silent")
    if peak_db >= CLIPPING_PEAK_DBFS:
        problems.append("clipping (peak at full scale)")
    return WavInfo(sample_rate, channels, sample_width, duration, peak_db, rms_db, problems)


def read_manifest(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write_manifest(path: Path, rows: list[dict[str, str]]) -> None:
    ordered = sorted(rows, key=lambda row: row["utt_id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(MANIFEST_FIELDS))
        writer.writeheader()
        writer.writerows(ordered)


def import_recording(
    root: Path,
    *,
    volunteer_code: str,
    number: int,
    source: Path,
    script_path: Path,
) -> dict[str, str]:
    """Check consent and the file, copy it into the layout and update the manifest."""
    volunteer = load_volunteer(root, volunteer_code)
    require_consent(volunteer)
    items = load_script(script_path)
    if number not in items:
        raise RecorderError(f"no question {prompt_id(number)} in the script")
    info = inspect_wav(source)
    if info.problems:
        raise RecorderError(f"{source.name}: " + "; ".join(info.problems))
    pid = prompt_id(number)
    target = root / "audio" / volunteer_code / f"{pid}.wav"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(source.read_bytes())
    row = {
        "utt_id": f"{volunteer_code}_{pid}",
        "volunteer": volunteer_code,
        "prompt_id": pid,
        "reference": str(items[number]["text"]),
        "wav": target.relative_to(root).as_posix(),
        "duration_s": f"{info.duration_s:.2f}",
        "sample_rate": str(info.sample_rate),
        "peak_dbfs": f"{info.peak_dbfs:.1f}",
        "rms_dbfs": f"{info.rms_dbfs:.1f}",
        "accent_region": str(volunteer["accent_region"]),
        "noise_profile": str(volunteer["noise_profile"]),
        "device": str(volunteer["device"]),
        "age_range": str(volunteer["age_range"]),
        "consent_version": str(volunteer["consent_version"]),
        "split": "test",
        "problems": "",
    }
    manifest = root / "manifest.csv"
    rows = [r for r in read_manifest(manifest) if r["utt_id"] != row["utt_id"]]
    rows.append(row)
    write_manifest(manifest, rows)
    return row
