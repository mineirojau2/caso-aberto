# Device lab

Reference devices (CLAUDE.md section 9). The founder buys them; this file records the model, chip, RAM and Android version of each. The bench collects these values itself (`python -m caso_bench check`), so copy them from its output.

| Tier | Device | Chip | RAM | Android | Status |
| --- | --- | --- | --- | --- | --- |
| Entry | to be chosen | | 4 GB | | not bought |
| Mid-range | Redmi (founder's phone, to confirm model) | | 8 GB (to confirm) | | not connected to the PC yet |
| Top | to be chosen | | 12 GB or more | | not bought |

Measurements are valid only on physical devices. Results from the no-USB path are `SELF_REPORTED`; see below. Emulator results must be marked `EMULATOR` in file names, logs and reports. The bench refuses emulators, so this should not happen.

## Running the bench without USB debugging (default for the founder)

The founder tests by installing APKs. Nothing needs USB debugging.

1. Install the debug APK from the `apk` job of the `engine` workflow (GitHub Actions artifact `imaginarium-sample-debug-apk`), or from `engine/sample/build/outputs/apk/debug/` if built on a PC. It is not a release build.
2. Open **Imaginarium Sample**, then **Modo bancada**. The screen shows the battery and whether the start conditions hold.
3. Set the phone to the protocol: battery 80 to 90 percent and unplugged, airplane mode on, brightness fixed, no other apps open, 10 minutes at rest. The app cannot check all of these, so note them in your test notes.
4. Tap **Iniciar sessão de 30 min**. The app refuses to start outside the battery or charging conditions unless you tick **Ignorar o protocolo**, and then the run is marked as a deviation.
5. When the session ends, the app saves `caso-bench_<UTC time>.json` in its own storage. Tap **Exportar a última sessão** and send the file to the PC (e-mail, Drive or WhatsApp). Repeat 3 times with 10 minutes of rest in between.
6. On the PC: `cd bench && python -m caso_bench import <file1> <file2> <file3>`. The output goes to `bench/results/<UTC time>_<model>_<scenario>_SELF_REPORTED/`.

**Results from this path are `SELF_REPORTED`.** The app measures itself, so they are not comparable with numbers measured from outside the phone without saying so.

### File format `caso-bench-session` version 1

A JSON object with the keys `format`, `format_version` (1), `app` (package, version_name, version_code, build_type, git_commit), `device` (model, android, sdk, chip, ram_gb), `scenario` (id, sha256, duration_s), `started_utc`, `duration_s`, `completed`, `protocol` (battery_start_pct, charging_at_start, deviations), `samples` (t_s, pss_kb, battery_pct, temp_c, charging) and `markers` (t_s, event, turn). The reader is `bench/caso_bench/export.py`, and the writer is `engine/sample/.../bench/BenchExportMeta.kt`. Change both together and bump `format_version`.

### Engine hooks

The engine calls `BenchHooks.endOfSpeech(turn)` when the VAD detects the end of the player's speech, and `BenchHooks.firstAudio(turn)` when the first audio sample of the reply reaches the output. Without these calls the file has samples but no latency. The engine does not exist yet, so latency has no source yet.

## Optional: running the bench over adb

Use this only when a phone is connected with USB debugging, for example for the founder's own tests. Nothing in the default path needs it.

Requirements on the PC: Android platform-tools (`adb`) on PATH, or `ADB=/path/to/adb`. Python 3.11 or newer. No third-party packages (the bench uses the standard library only).

1. Phone: enable Developer options and USB debugging, connect by USB, accept the RSA prompt.
2. `adb devices` must show the serial with `device` (not `unauthorized`).
3. `cd bench && python -m caso_bench devices` lists what adb sees.
4. `python -m caso_bench check --serial <serial>` prints the device profile (model, chip, RAM, Android) and the protocol start conditions. It exits with code 3 if the battery is outside 80 to 90 percent or the phone is charging.
5. The app under test: set `BENCH_PACKAGE` and `BENCH_ACTIVITY` (for example `.MainActivity`). `make bench` then runs the standard session 3 times.

`make bench` waits 10 minutes before the series (protocol), then runs one repetition of 30 minutes (use `--repetitions N` for more). Each repetition checks the start conditions again. Results go to `bench/results/<UTC time>_<model>_<scenario>/` and are not committed (see `.gitignore`). The series summary is `summary.md` in that folder; copy the numbers that matter into `docs/experiments.md` by hand, with the commit.

Dry runs (for example to test the bench itself) can use `--duration-s 120 --rest-minutes 0 --ignore-protocol`. The run is then recorded as a protocol deviation in `meta.json` and in the summary. A dry run is not a measurement for the report.

## Bench contract for the adb path (logcat markers)

The bench does not drive the UI. The app must support a bench mode:

- It is started with `am start -W -n <component> --ez caso_bench true --es scenario_id standard_session_v1`.
- In bench mode it plays the turns of `bench/scenarios/standard_session_v1.json` in order, looping until the duration ends, and injects the audio in the same way in every repetition (injected audio or the same speaker, fixed by the founder).
- It logs markers with tag `CasoBench` at level `I`, text `BENCH <event>` plus `turn=<n>` where it applies:
  - `BENCH session_start`
  - `BENCH end_of_speech turn=<n>`: when VAD detects the end of the player's speech;
  - `BENCH first_audio turn=<n>`: when the first sample of the reply reaches the audio output;
  - `BENCH session_done`: when the script ends (optional; otherwise the session ends on the time limit).

Perceived latency is `first_audio` minus `end_of_speech` for the same turn (see `docs/metrics.md`). The bench reads the markers with `logcat -v epoch`, which needs Android 8 or newer; confirm on the first device run.

## Standard session protocol (CLAUDE.md, section 9)

- Battery between 80 and 90 percent at the start, not charging; fixed brightness; airplane mode (except network tests); no other apps open; ambient temperature noted; 10 minutes at rest before each series.
- At least one valid session per scenario for now (founder's decision, 2026-12-01). With more than one repetition, report median, p90 and standard deviation; more repetitions are planned for the end of the project.
- Memory: peak PSS of the app process over the session. Battery: charge difference over the session (integer percent, so the resolution is 1 point; more repetitions are needed for small differences). Temperature: battery temperature at each sample.
