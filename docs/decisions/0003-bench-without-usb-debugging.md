# ADR 0003: Bench mode without USB debugging (self-reported sessions)

**Status:** accepted by the founder on 2026-11-30 (approval in the project thread, after the proposal). Confirm the `SELF_REPORTED` mark in the PR review, since CLAUDE.md rule 1 lists the marks `EMULATOR`, `SAMPLE` and `SYNTHETIC` and does not list this one.

**Context:** the founder cannot enable USB debugging on his phones and can only install APKs and test by hand. The bench in ADR 0002 and `bench/caso_bench` measured from outside the phone over adb. That path is now optional.

**Decision:**

- The sample app has a bench mode (`Modo bancada`). It runs the standard session on the phone, measures PSS (`Debug.MemoryInfo`), battery and temperature (`BatteryManager`), and receives the engine's markers (`end_of_speech`, `first_audio`) through `BenchHooks`. It checks the protocol start conditions itself and writes a `caso-bench-session` version 1 file in app storage. The founder shares the file from the app.
- `python -m caso_bench import FILE...` reads one file per repetition, checks the scenario hash against `bench/scenarios/standard_session_v1.json`, and writes the same summary as the adb path.
- Results from this path are marked `SELF_REPORTED` in folder names and summaries. The app measures itself, so an error in the app can distort the numbers and nothing outside the phone checks them.
- Debug APKs come from the `apk` job in `engine.yml` (GitHub Actions artifact). They are not release builds and not signed with a store key.
- The adb path stays as an option for the founder's own tests with a connected phone.

**Consequences:**

- Latency is measured only if the engine calls `BenchHooks`. Until the engine has a pipeline, bench mode produces samples but no latency. That is a known gap, and it is not reported as a result.
- Battery stays at 1-point resolution.
- The protocol items the app cannot check (airplane mode, fixed brightness, no other apps) are declared by the founder in his test notes. The file records the battery and charging state at start.
- Numbers from this path are not comparable with adb numbers without a note. Keep the marks in names and tables.
