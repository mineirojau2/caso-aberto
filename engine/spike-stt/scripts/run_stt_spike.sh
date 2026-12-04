#!/usr/bin/env bash
# Functional test for the whisper.cpp spike on the host.
# Needs a multilingual ggml model: set WHISPER_MODEL_PATH (e.g. ggml-base.bin).
# Without it the test is skipped (exit 77). Compares the transcript with the
# reference text (word error rate, stdlib Python). Timings are HOST numbers.
set -euo pipefail

here="$(cd "$(dirname "$0")/.." && pwd)"
build_dir="${BUILD_DIR:-$here/build}"
wav="${WAV_PATH:-$here/fixtures/ref_pt_01.wav}"
ref="${REF_TEXT:-$here/fixtures/ref_pt_01.txt}"
max_wer="${MAX_WER:-0.25}"   # smoke threshold for the spike, NOT the plan's target

if [[ -z "${WHISPER_MODEL_PATH:-}" || ! -f "$WHISPER_MODEL_PATH" ]]; then
  echo "SKIP: set WHISPER_MODEL_PATH to a multilingual ggml model (e.g. ggml-base.bin)"
  exit 77
fi

cmake -S "$here" -B "$build_dir" -DCMAKE_BUILD_TYPE=Release >/dev/null
cmake --build "$build_dir" --target whisper-cli -j "$(nproc 2>/dev/null || echo 2)" >/dev/null
cli="$(find "$build_dir" -name whisper-cli -type f | head -1)"

start=$(date +%s.%N)
hyp="$("$cli" -m "$WHISPER_MODEL_PATH" -l pt -f "$wav" -nt 2>/dev/null | tr -d '\n' | tr -s ' ' | sed 's/^ *//')"
end=$(date +%s.%N)

result="$(python3 - "$ref" "$hyp" "$wav" "$start" "$end" "$max_wer" <<'PY'
import re, sys, wave, unicodedata

ref_path, hyp, wav_path, start, end, max_wer = sys.argv[1:7]

def norm(text):
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", text)

def wer(ref, hyp):
    r, h = norm(ref), norm(hyp)
    d = list(range(len(h) + 1))
    for i, rw in enumerate(r, 1):
        prev, d[0] = d[0], i
        for j, hw in enumerate(h, 1):
            cur = min(d[j] + 1, d[j - 1] + 1, prev + (rw != hw))
            prev, d[j] = d[j], cur
    return d[len(h)] / max(len(r), 1)

with open(ref_path, encoding="utf-8") as f:
    ref = f.read()
with wave.open(wav_path) as w:
    audio_s = w.getnframes() / w.getframerate()
elapsed = float(end) - float(start)
score = wer(ref, hyp)
rtf = elapsed / audio_s if audio_s else float("nan")
print(f"HYP={hyp}")
print(f"SPIKE_RESULT runtime=whisper.cpp commit=197887742 audio_s={audio_s:.2f} "
      f"wall_s={elapsed:.2f} rtf={rtf:.3f} wer={score:.3f}")
print("PASS" if score <= float(max_wer) else "FAIL")
PY
)"
echo "$result"
if grep -q '^FAIL' <<<"$result"; then
  echo "FAIL: WER above the smoke threshold ($max_wer)" >&2
  exit 1
fi
echo "PASS: transcript within the smoke threshold (HOST run, not a device measurement)"
