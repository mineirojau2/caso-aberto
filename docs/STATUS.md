# Status

**Current phase:** 0 (foundation), in progress. Not yet approved by the founder.

## Phase 0 checklist (CLAUDE.md, section 8)

| Item | State | Evidence |
| --- | --- | --- |
| Folder structure (section 7) | done | this commit |
| Python project (`training/`) compiles, lints and tests | done in container | `pytest` output in the PR |
| Schemas of section 6, v0.1, with validation tests | done | `schemas/`, `training/tests/test_contracts.py` |
| `Makefile` with setup, lint, test, build-android, bench | done, except `make bench`: deferred to Phase 1 (needs the device bench). Run `make test` from the project root, not from `game/` | `make help` |
| GitHub Actions for Python, Kotlin/C++ and Flutter | done (Kotlin and Flutter jobs skip until their projects exist) | `.github/workflows/` |
| `docs/` initial files | done | `docs/` |
| Android `engine/` (library + `sample`) written: Gradle wrapper, NDK hello, JNI, sample activity | written; Gradle resolves plugins; **not compiled**: needs Android SDK, NDK and JDK 17 on the PC | `docs/setup_pc.md` |
| Flutter `game/` written: pubspec, screen, channel, tests, Kotlin bridge | written; **not compiled**: needs `flutter create` on the PC | `docs/setup_pc.md` |
| C++ NDK "hello" called from Kotlin and Flutter | written; **not run**: needs NDK and the PC steps | |
| `sample` app runs on a physical device | **pending**: the release APK the founder tested on the phone is the game (`game/`), not `engine/sample`. Install `engine/sample` and confirm it shows the C++ message | |

## Phase 0 done when

- `make test` passes from the project root on the founder's PC.
- `engine/sample` runs on a physical device and shows the C++ message.

The game APK on a physical device already shows the message (confirmed by the founder).

## Deferred to Phase 1

- `make bench` (device bench, needs a physical device over adb). The target exists but is a stub that exits with an error.

## Open decisions for the founder

- Branch for this phase: CLAUDE.md asks for `phase-0-foundation`. This work is on `claude/project-thread-jex82b` because the session is set up that way.
- `main` branch protection: approved by the founder, but the GitHub proxy refused the API call from the session. It must be set in GitHub: Settings, Branches, add rule for `main` (require pull request, 1 approval, no force push, no deletion).
