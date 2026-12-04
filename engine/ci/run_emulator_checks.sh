#!/usr/bin/env bash
# Runs PipelineEmulatorTest on a booted EMULATOR and keeps its output in emulator-results/.
# Called by .github/workflows/emulator.yml once the APKs are built. EMULATOR results only:
# functional checks, never performance measurements (CLAUDE.md rule 1).
set -uo pipefail

root="$(cd "$(dirname "$0")/../.." && pwd)"
out="$root/emulator-results"
apk_dir="$root/engine/spike-pipeline-android/build/outputs/apk"
app_apk="$apk_dir/debug/spike-pipeline-android-debug.apk"
test_apk="$apk_dir/androidTest/debug/spike-pipeline-android-debug-androidTest.apk"
models="${CASO_MODELS_DIR:-$HOME/caso-models}"
mkdir -p "$out"

app_id="dev.imaginarium.spike.pipeline"
tmp="/data/local/tmp/caso-models"

adb wait-for-device
adb install -r -t "$app_apk" || exit 1
adb install -r -t "$test_apk" || exit 1

# The app process cannot read /data/local/tmp (SELinux), so the models go into the app's own
# files folder. The shell reads them and run-as (debug build) writes them as the app user.
adb shell "rm -rf $tmp" && adb push "$models" /data/local/tmp/ || exit 1
copy_model() { # <folder under files/> <file name>
  adb shell "run-as $app_id mkdir -p files/$1" || return 1
  adb shell "cat $tmp/$2 | run-as $app_id sh -c 'cat > files/$1/$2'" || return 1
  adb shell "run-as $app_id ls -l files/$1/$2"
}
copy_model llm qwen2.5-0.5b-instruct-q4_k_m.gguf || exit 1
copy_model stt ggml-base-q5_1.bin || exit 1
copy_model piper pt_BR-cadu-medium.onnx || exit 1
copy_model piper pt_BR-cadu-medium.onnx.json || exit 1
adb shell "rm -rf $tmp"
adb logcat -c || true

adb shell am instrument -w -r \
  -e class dev.imaginarium.spike.pipeline.PipelineEmulatorTest,dev.imaginarium.spike.pipeline.OrchestratorEmulatorTest \
  dev.imaginarium.spike.pipeline.test/androidx.test.runner.AndroidJUnitRunner \
  | tee "$out/EMULATOR-instrumentation.txt"

adb logcat -d -s EMULATOR:I > "$out/EMULATOR-logcat.txt" || true
# Crash or native abort details, if any, for debugging.
adb logcat -d -b crash > "$out/EMULATOR-crash.txt" || true

if grep -q "^OK (" "$out/EMULATOR-instrumentation.txt"; then
  echo "EMULATOR: all checks passed"
  exit 0
fi
echo "EMULATOR: checks failed or did not finish (see EMULATOR-instrumentation.txt)" >&2
exit 1
