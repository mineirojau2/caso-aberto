# Status

**Current phase:** 0 (foundation), in progress, not yet approved by the founder. Phase 9 UI was started early on request, on a scripted engine; see below.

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

## Phase 9 (game UI), built ahead of the engine

| Item | State | Evidence |
| --- | --- | --- |
| Nine screens (CLAUDE.md phase 9) on a scripted engine behind `GameEngine` | done in container | `game/lib/screens/`, ADR 0002 |
| pt-BR, en, es strings; loading, empty and error states | done in container | `game/lib/l10n/*.arb` |
| `flutter analyze` and `flutter test` (31 tests) | done in container | `game/test/` |
| Run on a device, screen reader pass, performance | **pending**: needs an Android device | `docs/demo.md` |
| Real engine behind `GameEngine` (Pigeon or FFI) | **pending**: depends on phases 1 to 8 | |

## Open decisions for the founder

- Branch for this phase: CLAUDE.md asks for `phase-0-foundation`. This work is on `claude/project-thread-jex82b` because the session is set up that way.
- `main` branch protection: not configured yet. Changing it needs the founder's approval (rule 10).
