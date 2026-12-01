#!/usr/bin/env bash
# Installs the sample app and its test APK on a booted EMULATOR and runs DialogueEmulatorTest.
# Called by .github/workflows/emulator-text.yml after the APKs are built. EMULATOR results only:
# functional checks, never performance measurements (CLAUDE.md rule 1).
set -uo pipefail

root="$(cd "$(dirname "$0")/../.." && pwd)"
out="$root/emulator-results"
apk_dir="$root/engine/sample/build/outputs/apk"
app_apk="$apk_dir/debug/sample-debug.apk"
test_apk="$apk_dir/androidTest/debug/sample-debug-androidTest.apk"
test_package="dev.imaginarium.sample.test"
mkdir -p "$out"

adb wait-for-device
adb install -r -t "$app_apk" || exit 1
adb install -r -t "$test_apk" || exit 1
adb logcat -c || true

adb shell am instrument -w -r \
  -e class dev.imaginarium.sample.dialogue.DialogueEmulatorTest \
  "$test_package/androidx.test.runner.AndroidJUnitRunner" \
  | tee "$out/EMULATOR-instrumentation.txt"

adb logcat -d -s EMULATOR:I > "$out/EMULATOR-logcat.txt" || true
adb logcat -d -b crash > "$out/EMULATOR-crash.txt" || true

if grep -q "^OK (" "$out/EMULATOR-instrumentation.txt"; then
  echo "EMULATOR: text interrogation checks passed"
  exit 0
fi
echo "EMULATOR: checks failed or did not finish (see EMULATOR-instrumentation.txt)" >&2
exit 1
