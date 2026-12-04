#!/usr/bin/env python3
"""Listening test kit for Phase 7 (CLAUDE.md section 8).

Run from ``training/`` so that ``caso_training`` is importable:

    uv run python ../tools/listening_test/kit.py plan --cases ../tools/listening_test/cases.example.json
    uv run python ../tools/listening_test/kit.py synthesize --voice-dir /path/to/piper/voices
    uv run python ../tools/listening_test/kit.py form
    uv run python ../tools/listening_test/kit.py analyze --responses respostas.csv

Output goes to ``tools/listening_test/build/`` (git-ignored):

- ``build/internal/``: plan, key and manifest. Never send these to volunteers.
- ``build/volunteer/``: ``index.html`` and ``audio/``. Only this folder goes to volunteers.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

from caso_training.listening import (
    DEFAULT_SEED,
    SAMPLE_MARK,
    SpeechBackend,
    analyze,
    build_plan,
    pcm_to_wav,
    private_key,
    render_form,
    render_pcm,
)
from caso_training.prosody import Silence, Speech, load_voice_config

KIT_DIR = Path(__file__).resolve().parent
BUILD_DIR = KIT_DIR / "build"
INTERNAL_DIR = BUILD_DIR / "internal"
VOLUNTEER_DIR = BUILD_DIR / "volunteer"
FORM_TEMPLATE = KIT_DIR / "form_template.html"


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cmd_plan(args: argparse.Namespace) -> int:
    config = load_voice_config()
    cases = _read_json(Path(args.cases))
    plan = build_plan(cases, config, seed=args.seed)
    INTERNAL_DIR.mkdir(parents=True, exist_ok=True)
    _write_json(
        INTERNAL_DIR / "plan.json",
        [
            {
                "sample_id": s.sample_id,
                "case_id": s.case_id,
                "character": s.character,
                "character_label": s.character_label,
                "variant": s.variant,
                "voice_id": s.voice_id,
                "is_lie": s.is_lie,
                "prosody": s.prosody,
                "segments": [_segment_dict(seg) for seg in s.segments],
                "text": s.text,
            }
            for s in plan
        ],
    )
    _write_json(INTERNAL_DIR / "key.json", private_key(plan))
    print(f"plan: {len(plan)} samples in {INTERNAL_DIR / 'plan.json'}")
    return 0


def _segment_dict(seg: Any) -> dict[str, Any]:
    if hasattr(seg, "ms"):
        return {"silence_ms": seg.ms}
    return {"text": seg.text, "length_scale": seg.length_scale, "pitch_shift": seg.pitch_shift}


def cmd_synthesize(args: argparse.Namespace) -> int:
    if args.backend == "piper":
        from piper_backend import PiperBackend

        backend: SpeechBackend = PiperBackend(Path(args.voice_dir))
    else:  # pragma: no cover - argparse restricts choices
        raise SystemExit(f"unknown backend: {args.backend}")

    plan_rows = _read_json(INTERNAL_DIR / "plan.json")
    audio_dir = VOLUNTEER_DIR / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    manifest: list[dict[str, Any]] = []
    for row in plan_rows:
        segments = row["segments"]
        pcm = _render_from_dicts(segments, backend, row["voice_id"])
        rate = backend.sample_rate_for(row["voice_id"])
        name = f"{SAMPLE_MARK}_{row['sample_id']}.wav"
        (audio_dir / name).write_bytes(pcm_to_wav(pcm, rate))
        manifest.append(
            {
                "file": name,
                "sample_id": row["sample_id"],
                "backend": args.backend,
                "sample_rate": rate,
                "duration_s": round(len(pcm) / 2 / rate, 3),
                # Piper has no pitch control; pitch_shift is recorded but not rendered yet.
                "pitch_shift_rendered": False,
            }
        )
        print(f"wrote {name}")
    _write_json(INTERNAL_DIR / "manifest.json", manifest)
    return 0


def _render_from_dicts(
    segments: list[dict[str, Any]], backend: SpeechBackend, voice_id: str
) -> bytes:
    typed: list[Speech | Silence] = []
    for seg in segments:
        if "silence_ms" in seg:
            typed.append(Silence(int(seg["silence_ms"])))
        else:
            typed.append(Speech(seg["text"], float(seg["length_scale"]), float(seg["pitch_shift"])))
    return render_pcm(typed, backend, voice_id)


def cmd_form(args: argparse.Namespace) -> int:
    plan_rows = _read_json(INTERNAL_DIR / "plan.json")
    samples = [
        {
            "id": r["sample_id"],
            "file": f"audio/{SAMPLE_MARK}_{r['sample_id']}.wav",
            "character": r["character_label"],
        }
        for r in plan_rows
    ]
    VOLUNTEER_DIR.mkdir(parents=True, exist_ok=True)
    html = render_form(samples, FORM_TEMPLATE.read_text(encoding="utf-8"))
    (VOLUNTEER_DIR / "index.html").write_text(html, encoding="utf-8")
    print(f"form: {VOLUNTEER_DIR / 'index.html'} ({len(samples)} samples)")
    return 0


def cmd_analyze(args: argparse.Namespace) -> int:
    key = _read_json(INTERNAL_DIR / "key.json")
    with open(args.responses, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    result = analyze(rows, key)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_plan = sub.add_parser("plan", help="blinded plan and private key from a cases file")
    p_plan.add_argument("--cases", required=True)
    p_plan.add_argument("--seed", type=int, default=DEFAULT_SEED)
    p_plan.set_defaults(func=cmd_plan)

    p_synth = sub.add_parser("synthesize", help="render WAV samples from build/internal/plan.json")
    p_synth.add_argument("--backend", choices=["piper"], default="piper")
    p_synth.add_argument("--voice-dir", required=True, help="folder with <voice_id>.onnx files")
    p_synth.set_defaults(func=cmd_synthesize)

    p_form = sub.add_parser("form", help="write the volunteer form to build/volunteer/")
    p_form.set_defaults(func=cmd_form)

    p_an = sub.add_parser("analyze", help="summarise returned CSV ratings against the key")
    p_an.add_argument("--responses", required=True)
    p_an.set_defaults(func=cmd_analyze)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
