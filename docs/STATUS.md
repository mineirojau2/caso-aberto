# Status

**Current phase:** 0 (foundation), in progress, plus Phase 6 (mind policy) in progress on the same branch. Not yet approved by the founder.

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

## Phase 6: mind policy and simulated detectives

Status: implemented and tested on simulated games. Not on-device.

| Item | State | Evidence |
| --- | --- | --- |
| BeliefState tracker, accuracy test on simulated games with known truth | done | `training/tests/test_mind.py`, `training/caso_training/mind/belief.py` |
| Five simulated detective styles | done | `training/caso_training/mind/detectives.py` |
| Small policy network (DialogAct, emotion, intensity), JSON export | done | `training/caso_training/mind/policy.py`, `training/reports/SYNTHETIC_SAMPLE_policy_v0.1.json` |
| Offline RL loop with reward: not caught too early, case not impossible, target win rate | done | `training/caso_training/mind/rl.py`, ADR 0002 |
| Real run with fixed seeds, report | done (SYNTHETIC_SAMPLE, stub case only) | `training/reports/SYNTHETIC_SAMPLE_phase6_report.md` |
| Case from the Phase 3 generator | pending: a stub case is used | `training/caso_training/mind/stub_case.py` |
| On-device learning in the app, memory, time, battery on a phone | pending: needs a physical device | |

Reproduce: `cd training && python -m caso_training.mind.evaluate` (about 15 s on the container CPU).

