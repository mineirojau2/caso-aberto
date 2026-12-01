# Status

**Current phase:** 0 (foundation), in progress. Not yet approved by the founder.

**Phase 3 (Mundo):** code and tests done on `claude/project-thread-urc3fn`; PR opened for review, not merged. See `docs/world.md`.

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

## Open decisions for the founder

- Branch for this phase: CLAUDE.md asks for `phase-0-foundation`. This work is on `claude/project-thread-jex82b` because the session is set up that way.
- `main` branch protection: not configured yet. Changing it needs the founder's approval (rule 10).

## Phase 3 (Mundo), CLAUDE.md section 8

| Item | State | Evidence |
| --- | --- | --- |
| Symbolic generator of CaseSpec from a seed (theft, sabotage, disappearance) | done | `training/caso_training/world/generator.py` |
| Verifier: schema, possible timeline, single culprit, solvability by discoverable clues | done | `world/verifier.py`, `world/solver.py` |
| Truth table and fiscal API | done | `world/truth.py`, `world/fiscal.py` |
| Difficulty control (suspects, false clues, lies) | done (ranges only; not calibrated with players) | `world/config.py` |
| Property-based and mutation tests | done, 45 tests pass | `training/tests/test_world_*.py` |
| 10,000-case batch, pass rate and failure reasons | done: FULL RUN, 10000 of 10000 passed, 0 failures | `training/reports/world_batch_10000_FULL_RUN.md` |
| Pass rate of at least 95% | met (see the batch note: by construction, the verifier is tested by mutations) | same report |

Open for the founder: approve Fase 3, and decide whether the 100% pass rate should be backed by a harder generator
before the Fase 4 work starts. Hypothesis (MPL-2.0) was added as a dev-only dependency; see `docs/third_party.md`.
