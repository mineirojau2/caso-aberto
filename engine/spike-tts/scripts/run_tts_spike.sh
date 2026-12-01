#!/usr/bin/env bash
# Functional test for the Piper TTS spike on the host. INTERNAL USE ONLY.
# Piper (GPL-3.0, via the piper-tts package) is allowed only for internal tests,
# per the founder's decision of 2026-12-01. Do not ship this output or the runtime.
#
# Needs:
#   PIPER_PYTHON       a python with piper-tts installed (e.g. a venv)
#   PIPER_VOICE_ONNX   pt_BR voice model, e.g. pt_BR-cadu-medium.onnx (+ .onnx.json next to it)
#   WHISPER_MODEL_PATH ggml-base.bin, to check the clip with the STT spike (optional)
# Without PIPER_PYTHON or PIPER_VOICE_ONNX the test is skipped (exit 77).
set -euo pipefail

here="$(cd "$(dirname "$0")/.." && pwd)"
repo="$(cd "$here/../.." && pwd)"
text="$here/fixtures/tts_pt_01.txt"
out_dir="${OUT_DIR:-$here/build}"
mkdir -p "$out_dir"
wav="$out_dir/tts_pt_01.wav"

if [[ -z "${PIPER_PYTHON:-}" || -z "${PIPER_VOICE_ONNX:-}" || ! -f "$PIPER_VOICE_ONNX" ]]; then
  echo "SKIP: set PIPER_PYTHON (python with piper-tts) and PIPER_VOICE_ONNX (pt_BR .onnx)"
  exit 77
fi

start=$(date +%s.%N)
"$PIPER_PYTHON" -m piper --model "$PIPER_VOICE_ONNX" --output_file "$wav" < "$text" 2>/dev/null
end=$(date +%s.%N)

# Structural check: a WAV of plausible length for the sentence.
python3 - "$wav" "$start" "$end" <<'PY'
import sys, wave
path, start, end = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
with wave.open(path) as w:
    rate, frames = w.getframerate(), w.getnframes()
dur = frames / rate
if dur < 2.0 or dur > 20.0:
    print(f"FAIL: duration {dur:.2f}s outside 2..20 s", file=sys.stderr)
    sys.exit(1)
rtf = (float(end) - float(start)) / dur
print(f"SPIKE_RESULT runtime=piper-tts-1.8.0 audio_s={dur:.2f} wall_s={float(end)-float(start):.2f} rtf={rtf:.3f} sample_rate={rate}")
PY

echo "PASS: clip generated: $wav (HOST run, INTERNAL, not a device measurement)"

# Intelligibility: send the clip through the STT spike (same reference text).
stt_script="$repo/engine/spike-stt/scripts/run_stt_spike.sh"
if [[ -n "${WHISPER_MODEL_PATH:-}" && -f "$WHISPER_MODEL_PATH" && -f "$stt_script" ]]; then
  WAV_PATH="$wav" REF_TEXT="$text" WHISPER_MODEL_PATH="$WHISPER_MODEL_PATH" \
    BUILD_DIR="${STT_BUILD_DIR:-$repo/engine/spike-stt/build}" "$stt_script"
else
  echo "NOTE: intelligibility check not run (needs WHISPER_MODEL_PATH and the engine/spike-stt script)"
fi
