# Status

**Current phase:** 0 (foundation), done. Waiting for the founder's approval before Phase 1 starts (CLAUDE.md, rule 11).

## Phase 0 checklist (CLAUDE.md, section 8)

| Item | State | Evidence |
| --- | --- | --- |
| Folder structure (section 7) | done | repository layout |
| Python project (`training/`) compiles, lints and tests | done | `make test` on the founder's PC: 24 passed; CI `python` green |
| Android `engine/` (library + `sample`) compiles and tests | done | founder's PC: `gradlew.bat test` BUILD SUCCESSFUL; CI `engine` green on an earlier `main` commit |
| Flutter `game/` compiles and tests | done | founder's PC: `flutter test` 3 passed; CI `game` green on `main` |
| C++ NDK "hello" called from Kotlin and Flutter | done | release APK of `game/` shows "Imaginarium native OK" on the founder's phone |
| `sample` app runs on a physical device and shows the C++ message | done | founder's phone shows "Imaginarium native OK" |
| `Makefile` with setup, lint, test, build-android, bench | done, except `make bench` (deferred, see below) | `make help`; `make test` passes from the project root |
| GitHub Actions with lint and tests for Kotlin, Python and Flutter | done | `.github/workflows/` (`python`, `engine`, `game`) |
| `docs/` initial files | done | `docs/` |
| Schemas of section 6, v0.1, with validation tests | done | `schemas/` (grouped in two files: `case_spec` and `dialog_act` are separate, the other contracts share `remaining.schema.json`); `training/tests/test_contracts.py` |

## Deferred to Phase 1

- `make bench`: the target exists but is a stub that exits with an error. It needs a physical device over adb and belongs to the Phase 1 bench (CLAUDE.md, section 8, Phase 1).

## Notes from Phase 0

- Phase 0 work landed on `main` through PRs #1, #2, #3, #4 and #5. Several were merged before their checks finished, so `main` briefly had red checks (`engine` in #1, `game` in #4). Both were fixed in #2, #3 and #5.
- The `game` analyzer rule `deprecated_member_use` is silenced in `game/lib/main.dart`, temporarily. It stays until the license of `package:material_ui` is recorded in `docs/third_party.md`, then the import can move.
- `make` runs under Windows cmd.exe: the Makefile uses `gradlew.bat` there.

## Open decisions for the founder

- `main` branch protection: approved, but the GitHub proxy refused the API call from the session. It must be set in GitHub: Settings, Branches, add rule for `main` (require pull request, 1 approval, no force push, no deletion).
- Phase 1 starts only after the founder approves Phase 0.
