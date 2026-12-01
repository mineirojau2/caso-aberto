#!/usr/bin/env python3
"""Voice recorder for the Phase 2 speech test set (CLAUDE.md section 8, Fase 2).

Run from ``training/`` (after ``make setup``), so that ``caso_training`` is importable::

    uv run python ../tools/recorder/recorder.py init   --root ../tools/recorder/data
    uv run python ../tools/recorder/recorder.py volunteer --root ../tools/recorder/data
    uv run python ../tools/recorder/recorder.py import --root ../tools/recorder/data --volunteer V001 --folder ~/gravacoes/V001
    uv run python ../tools/recorder/recorder.py record --root ../tools/recorder/data --volunteer V001   # needs sounddevice
    uv run python ../tools/recorder/recorder.py status --root ../tools/recorder/data
    uv run python ../tools/recorder/recorder.py withdraw --root ../tools/recorder/data --volunteer V001

Recordings made with a phone or any other app can be imported: 16 kHz, 16-bit,
mono WAV files named ``Q001.wav`` to ``Q300.wav``, one folder per volunteer.
``record`` (live capture from a microphone) uses the optional ``sounddevice``
package. It was not run on hardware in this work (no microphone in the build container).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import time
import wave
from datetime import datetime, timezone
from pathlib import Path

from caso_training.stt.recorder import (
    ACCENT_REGIONS,
    AGE_RANGES,
    CONSENT_TEXT_PT_BR,
    CONSENT_VERSION,
    DEVICES,
    NOISE_PROFILES,
    TARGET_SAMPLE_RATE,
    RecorderError,
    import_recording,
    load_script,
    load_volunteer,
    prompt_id,
    read_manifest,
    register_volunteer,
    require_consent,
    utc_now,
)

TOOL_DIR = Path(__file__).resolve().parent
DEFAULT_SCRIPT = TOOL_DIR / "prompts" / "perguntas_pt_br_v1.json"
FILENAME = re.compile(r"^Q(\d{3})\.wav$", re.IGNORECASE)


def _ask(question: str, choices: tuple[str, ...]) -> str:
    options = ", ".join(choices)
    while True:
        answer = input(f"{question} ({options}): ").strip()
        if answer in choices:
            return answer
        print(f"  escolha uma das opções: {options}")


def cmd_init(args: argparse.Namespace) -> int:
    root: Path = args.root
    info = root / "dataset.json"
    if info.exists():
        print(f"já existe: {info}")
        return 0
    root.mkdir(parents=True, exist_ok=True)
    # "real" only for recordings of people. Test fixtures must write "SAMPLE" by hand.
    info.write_text(
        json.dumps(
            {
                "status": "real",
                "script": str(DEFAULT_SCRIPT.name),
                "consent_version": CONSENT_VERSION,
                "created_at": utc_now(),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"dataset criado em {root}")
    return 0


def cmd_volunteer(args: argparse.Namespace) -> int:
    root: Path = args.root
    print(CONSENT_TEXT_PT_BR)
    accepted = input("> ").strip()
    print("Responda as perguntas abaixo. Não informe nome nem dados que identifiquem a pessoa.")
    record = register_volunteer(
        root,
        accepted_text=accepted,
        accent_region=_ask("Região onde você cresceu", ACCENT_REGIONS),
        noise_profile=_ask("Ambiente da gravação", NOISE_PROFILES),
        device=_ask("Equipamento", DEVICES),
        age_range=_ask("Faixa etária", AGE_RANGES),
        notes=input("Observações sobre o ambiente (opcional, sem dados pessoais): ").strip(),
    )
    print(f"voluntário registrado: {record['code']}")
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    root: Path = args.root
    sources: list[Path] = []
    if args.folder:
        sources = sorted(Path(args.folder).expanduser().glob("*.wav"))
    sources += [Path(p).expanduser() for p in args.files]
    if not sources:
        raise RecorderError("no WAV files given")
    imported = 0
    for source in sources:
        match = FILENAME.match(source.name)
        if not match:
            print(f"ignorado (nome deve ser Q001.wav a Q300.wav): {source}")
            continue
        try:
            row = import_recording(
                root,
                volunteer_code=args.volunteer,
                number=int(match.group(1)),
                source=source,
                script_path=DEFAULT_SCRIPT,
            )
        except RecorderError as error:
            print(f"recusado: {source.name}: {error}")
            continue
        imported += 1
        print(f"ok {row['utt_id']} ({row['duration_s']} s, pico {row['peak_dbfs']} dBFS)")
    print(f"{imported} de {len(sources)} arquivos importados")
    return 0 if imported else 1


def cmd_record(args: argparse.Namespace) -> int:
    try:
        import sounddevice  # type: ignore
    except ImportError:
        print("record precisa do pacote opcional sounddevice (pip install sounddevice).")
        print("Sem ele, grave com outro app e use o comando import.")
        return 2
    root: Path = args.root
    require_consent(load_volunteer(root, args.volunteer))
    items = load_script(DEFAULT_SCRIPT)
    numbers = [n for n in sorted(items) if n >= args.start]
    max_frames = int(args.max_seconds * TARGET_SAMPLE_RATE)
    with tempfile.TemporaryDirectory() as scratch:
        for number in numbers:
            print(f"\n{prompt_id(number)}: {items[number]['text']}")
            input("Enter para começar a gravar. ")
            started = time.perf_counter()
            buffer = sounddevice.rec(
                max_frames, samplerate=TARGET_SAMPLE_RATE, channels=1, dtype="int16"
            )
            input("Gravando. Enter para parar. ")
            sounddevice.stop()
            elapsed = min(time.perf_counter() - started, args.max_seconds)
            frames = buffer[: int(elapsed * TARGET_SAMPLE_RATE)]
            path = Path(scratch) / f"{prompt_id(number)}.wav"
            with wave.open(str(path), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(TARGET_SAMPLE_RATE)
                wav.writeframes(frames.tobytes())
            try:
                row = import_recording(
                    root,
                    volunteer_code=args.volunteer,
                    number=number,
                    source=path,
                    script_path=DEFAULT_SCRIPT,
                )
                print(f"ok ({row['duration_s']} s, pico {row['peak_dbfs']} dBFS)")
            except RecorderError as error:
                print(f"recusado: {error}. Grave de novo.")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    root: Path = args.root
    rows = read_manifest(root / "manifest.csv")
    volunteers = sorted({r["volunteer"] for r in rows})
    total = len(load_script(DEFAULT_SCRIPT))
    print(f"roteiro: {total} perguntas; gravações: {len(rows)}; voluntários: {len(volunteers)}")
    for code in volunteers:
        mine = [r for r in rows if r["volunteer"] == code]
        withdrawn = bool(load_volunteer(root, code).get("withdrawn_at"))
        print(
            f"  {code}: {len(mine)} gravações" + (" (consentimento retirado)" if withdrawn else "")
        )
    return 0


def cmd_withdraw(args: argparse.Namespace) -> int:
    """Mark consent as withdrawn. Audio is not deleted here; the founder deletes it by hand."""
    root: Path = args.root
    record = load_volunteer(root, args.volunteer)
    record["withdrawn_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    path = root / "volunteers" / f"{args.volunteer}.json"
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{args.volunteer}: marcado como retirado. Apague os áudios em audio/{args.volunteer}/.")
    print("O avaliador já ignora este voluntário.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Voice recorder for the Phase 2 test set")
    sub = parser.add_subparsers(dest="command", required=True)

    def add_root(p: argparse.ArgumentParser) -> None:
        p.add_argument("--root", type=Path, required=True, help="dataset folder (git-ignored)")

    p_init = sub.add_parser("init", help="create the dataset folder")
    add_root(p_init)
    p_init.set_defaults(func=cmd_init)

    p_vol = sub.add_parser("volunteer", help="consent and metadata of one volunteer")
    add_root(p_vol)
    p_vol.set_defaults(func=cmd_volunteer)

    p_imp = sub.add_parser("import", help="import WAV files recorded elsewhere")
    add_root(p_imp)
    p_imp.add_argument("--volunteer", required=True)
    p_imp.add_argument("--folder", type=str, help="folder with Q001.wav ...")
    p_imp.add_argument("files", nargs="*", type=str)
    p_imp.set_defaults(func=cmd_import)

    p_rec = sub.add_parser("record", help="record live from the microphone (optional)")
    add_root(p_rec)
    p_rec.add_argument("--volunteer", required=True)
    p_rec.add_argument("--start", type=int, default=1, help="first question number")
    p_rec.add_argument("--max-seconds", type=float, default=15.0)
    p_rec.set_defaults(func=cmd_record)

    p_status = sub.add_parser("status", help="counts per volunteer")
    add_root(p_status)
    p_status.set_defaults(func=cmd_status)

    p_wd = sub.add_parser("withdraw", help="mark consent as withdrawn")
    add_root(p_wd)
    p_wd.add_argument("--volunteer", required=True)
    p_wd.set_defaults(func=cmd_withdraw)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        code: int = args.func(args)
        return code
    except RecorderError as error:
        print(f"erro: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
