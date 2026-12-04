# 0016: the case the game plays is a generated document (CaseDocument 0.1)

Status: accepted (Phase 4-8 bridge). Applies to the Caso Aberto game (`game/`) and the SDK sample.

## Context

The game plays one case per build. Until now it was the bundled file `dialogue/case_seed3.json`, which
the app labelled `SAMPLE` and called "Caso de amostra". That file is already the output of the Mundo
generator (`training/caso_training/world/generator.py`) for seed 3, and it passes the verifier. What was
still wrong was the label: a generated case was presented as a sample, and the marker did not say it is
synthetic data (CLAUDE.md rule 1).

The phone cannot run the Python generator, so a new case per match needs either the generator ported to
Kotlin or a set of pre-generated documents. That choice is not made here (see "Not decided").

## Decision

1. **Format the app reads:** `CaseDocument`, schema `0.1`, as written by
   `training/caso_training/dialogue/export_case.py` and read by `engine/dialogue-core` (`Models.kt`):
   - `schema_version`: `"0.1"`.
   - `marker`: `"SYNTHETIC"`. The case is generated from a seed by the Mundo and is not a measurement.
   - `spec`: the generator's `CaseSpec` 0.1 dict. The app reads `seed`, `setting`, `culprit`,
     `characters`, `timeline`, `facts`, `planned_lies`. Other keys (`clues`, `victim_or_target`,
     `solution_path`, ...) are ignored by the reader, as `ignoreUnknownKeys` allows.
   - `questions`: `[{who, minutes}]`, the suspect questions the Mente asks, in script order.
   - `control_replies`: one template reply per question, the parity reference the Kotlin loop must match.
2. **Only verified cases are exported.** `build_document` raises when the verifier fails the seed.
3. **Seed 3 is kept** as the bundled case. Changing it would change `caseId` (`seed00003`) and the
   dialogue tests. The asset is byte-identical to `export_case --seed 3` (test in
   `training/tests/test_export_case.py`), and the copy in `engine/sample` is the same file.
4. **Label:** `marker` changes from `SAMPLE` to `SYNTHETIC`. The game title changes from
   "Caso de amostra: <lugar>" to "Caso: <lugar>".
5. No schema bump: `marker` is a free string and no field changes. Any future field change bumps the version.

## Consequences

- The game and the sample app read the same document, checked by a Python test.
- The Kotlin code was edited but not compiled here (no Android SDK in this environment). The APK job in
  CI builds it, and `CaseSessionTest` and `DialogueTest` read the same seed 3 file.

## Not decided

- How the game gets a new case per match on the phone: port the generator to Kotlin, or bundle N
  pre-generated documents and pick one. This needs the founder's decision because it changes the
  architecture (CLAUDE.md rule 10). The format above works for both options.
