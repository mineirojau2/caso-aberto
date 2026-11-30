# Status

**Current phase:** 1 (measurement bench and runtime choice), in progress on branch `phase-1-bench`. Phase 0 is merged into `main` (PR #6).

Phase 1 is not finished. The bench code and its unit tests are done. The device measurements, the spikes and the ADRs for the runtimes wait for the reference devices (see below). The founder reviews the phase before Phase 2 (CLAUDE.md, rule 11).

## Phase 1 checklist (CLAUDE.md, section 8)

| Item | State | Evidence |
| --- | --- | --- |
| Bench in `bench/`: install, run scenarios, latency, PSS, battery, temperature, CSV and Markdown | done (code); not run on a device | `bench/caso_bench/`, `make bench-test` (13 unit tests pass) |
| `make bench` works for real (no stub) | done; fails with a clear message without a device | `make bench` exits with the adb error or the missing-device message |
| Standard session protocol documented | done (draft scenario) | `docs/device_lab.md`, `bench/scenarios/standard_session_v1.json` (DRAFT, founder to review) |
| Metric definitions | done | `docs/metrics.md` |
| Spikes for each candidate (LLM, STT, VAD, TTS) on the reference devices | pending: plan only | `docs/spikes.md` |
| Comparison table with real results and ADRs for each choice | pending: devices and spikes | ADR 0002 (proposed) |
| Memory and latency budget per module and device | done as a plan; to validate | `docs/budget.md` (not measured) |

## Pending from the founder

1. **Connect the Redmi to the PC** with USB debugging on, accept the prompt, and run `adb devices`. Then `cd bench && python -m caso_bench check` shows the device profile. Send me the output so I can fill `docs/device_lab.md`.
2. **Confirm the Redmi's RAM** (8 GB is assumed in the table). Buy or name the entry (4 GB) and top devices.
3. **Review the draft standard session** in `bench/scenarios/standard_session_v1.json`: the player turns and whether the audio is injected or played through a speaker.
4. **Name the app under test** for bench mode (package and activity). The app `engine/sample` must implement the bench contract in `docs/device_lab.md` before a run is possible. Until then, `make bench` can only check the device, not measure the app.
5. **Set the `main` branch protection** in GitHub if it is still missing (from Phase 0).

## Notes from Phase 1

- The bench uses only the Python standard library, so it runs without `uv`.
- `make test` runs the bench unit tests after the training tests. `make test` also runs the Gradle tests, which need the Android toolchain on the PC.
- Model versions are not recorded by the bench yet. They must be added to the app contract before the first real report.
- Raw bench output is in `bench/results/` and is not committed.
