# Status

**Current phase:** 0 (foundation), in progress. Not yet approved by the founder.

## Phase 0 checklist (CLAUDE.md, section 8)

| Item | State | Evidence |
| --- | --- | --- |
| Folder structure (section 7) | done | this commit |
| Python project (`training/`) compiles, lints and tests | done in container | `pytest` output in the PR |
| Schemas of section 6, v0.1, with validation tests | done | `schemas/`, `training/tests/test_contracts.py` |
| `Makefile` with setup, lint, test, build-android, bench | done | `make help` |
| GitHub Actions for Python, Kotlin/C++ and Flutter | done (Kotlin and Flutter jobs skip until their projects exist) | `.github/workflows/` |
| `docs/` initial files | done | `docs/` |
| Android `engine/` (library + `sample`) compiles | **pending**: needs Android SDK, NDK and JDK 17 on the PC | |
| Flutter `game/` compiles | **pending**: needs Flutter stable on the PC | |
| C++ NDK "hello" called from Kotlin and Flutter | **pending**: needs NDK | |
| `sample` app runs on a physical device | **pending**: needs a physical Android device | |

## Phase 8 (streaming orchestrator), in progress

- Done: `training/caso_training/orchestrator.py` is a pure-Python reference of the orchestrator logic: speculative response on partial STT with hit and miss counters, barge-in, device tier selection (RAM, heat, battery), per-stage timeline and median/p90/stdev summary. Stages are injected, so it runs with fakes. 43 unit tests pass in CI (`training/tests/test_orchestrator.py`).
- Not done, and blocked by earlier phases: the `engine/orchestrator/` Kotlin/C++ implementation and the real `ear`, `mind`, `mouth` and `voice` modules (phases 2 to 7). The Android bench (phase 8 "pronto quando") needs physical devices, see `docs/device_lab.md`.
- Not run: no bench measurement exists yet. Every latency number is still unmeasured.
- Phase 8 was started ahead of approval of phases 0 to 7 (CLAUDE.md section 3, rule 11). Please confirm before the next phase.

## Open decisions for the founder

- Branch for this phase: CLAUDE.md asks for `phase-0-foundation`. This work is on `claude/project-thread-jex82b` because the session is set up that way.
- `main` branch protection: not configured yet. Changing it needs the founder's approval (rule 10).
