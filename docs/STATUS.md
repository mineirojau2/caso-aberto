# Status

**Current phase:** 1 (measurement bench and runtime choice). PR #7 (bench and measurement plan) is merged into `main`. The no-USB path is on branch `phase-1-no-adb`, with its PR open to `main`, not merged.

Phase 1 is not finished. The founder cannot enable USB debugging, so the default path is the app's bench mode with a file export (ADR 0003). The device measurements, the spikes and the runtime ADRs are still pending.

## Phase 1 checklist (CLAUDE.md, section 8)

| Item | State | Evidence |
| --- | --- | --- |
| Bench in `bench/`: adb path (optional) and file import (default) | done (code); not run on a phone | `bench/caso_bench/` (`run`, `import`); `make bench-test` (21 tests pass) |
| `make bench` runs the adb path for real | done; fails with a clear message without a device | `make bench` |
| App bench mode: protocol checks, PSS, battery, temperature, export file | written, not compiled here (no Android SDK in the working container) | `engine/sample/src/main/kotlin/dev/imaginarium/sample/bench/`, unit tests in `engine/sample/src/test`; the CI `engine` job and the new `apk` job compile them on GitHub |
| Scenario shared by the app and the bench | done; a test checks that the app's asset equals the bench file | `bench/scenarios/standard_session_v1.json`, `engine/sample/src/main/assets/bench/` |
| Debug APK for hand installs | written; CI job `apk` produces the artifact | `.github/workflows/engine.yml` |
| Engine calls `BenchHooks` for latency | pending: the engine has no pipeline yet | `engine/sample` has no speech path |
| Measurements on a phone | pending: founder installs the APK and runs one valid VAD spike session (the spike alone, per the founder's change of 2026-12-01; the standard protocol still asks for 3 repetitions, CLAUDE.md section 9) | `docs/device_lab.md` |
| Spikes for each candidate | pending: plan only | `docs/spikes.md` |
| Runtime ADRs with real results | drafts with one-run spike evidence, none chosen: speech synthesis, speech recognition (misses the latency target), language model | ADR 0002 (proposed); `docs/decisions/0004`, `0005`, `0006` (proposed) |
| Memory and latency budget | plan, with one-run spike numbers beside the targets; memory not measured | `docs/budget.md` |

## Pending from the founder

1. Install the debug APK from the `apk` job of the `engine` workflow (or build it) and open **Modo bancada**.
2. Run the standard session 3 times with the protocol, export each file and send them to the PC. The PC runs `python -m caso_bench import <files>`.
3. Confirm the `SELF_REPORTED` mark (ADR 0003 and the PR review).
4. Review the draft scenario in `bench/scenarios/standard_session_v1.json`.
5. Tell me whether the engine should start the latency hooks next, as the speech pipeline is still missing.

## Notes from Phase 1

- The bench uses only the Python standard library.
- The Kotlin code in the sample app was written without an Android toolchain in the working container. Its compile and unit tests run only in CI, so check the first CI run before trusting it.
- Model versions are not recorded yet. They must be added to the app's file before any real report.
- Raw output goes to `bench/results/` and is not committed.
- Emulator CI (`.github/workflows/emulator.yml`): the pipeline app (`engine/spike-pipeline-android`) runs `PipelineEmulatorTest` on an x86_64 emulator (API 34). Models are downloaded in the job, checked by sha256 and cached, never committed. Every result line is marked `EMULATOR`. These are functional checks, not measurements: no timing or memory number from the emulator is a result. The first run is pending on this PR; it has not been run yet.
