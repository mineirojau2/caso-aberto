# World (Fase 3): case generator, verifier, truth table, fiscal

Code: `training/caso_training/world/`. Tests: `training/tests/test_world_*.py`.
Nothing here uses a language model. The generator is symbolic and seeded.

## Pipeline

1. `generator.generate(seed)` builds a `CaseSpec` v0.1 (schema in `schemas/case_spec.schema.json`).
2. `verifier.verify(spec)` checks the spec independently and returns the failed rules by code.
3. `truth.TruthTable` is the only source of facts. `fiscal.Fiscal` checks each line of dialogue against it.
4. `batch` runs N seeds and writes a report that says how many pass and why the others fail.

## Fact and clue ids

Ids encode their proposition, so no code parses Portuguese text:

| Id | Meaning |
| --- | --- |
| `crime:<room>@<HH:MM>` | the crime happened in `<room>` at that time |
| `at:<who>:<room>@<HH:MM>` | `<who>` was in `<room>` at that time |
| `motive:<who>` | `<who>` has the motive in the character sheet |
| `clue:scene`, `clue:trace`, `clue:alibi:<who>`, `clue:motive:<who>`, `clue:false:<n>` | physical evidence |

Timeline rule: a character stays in `where` from an event's `t` until their next event.
The crime is the event whose `action` starts with `crime: `. That convention is part of
CaseSpec v0.1 and is documented here, not in the schema.

## Solvability (elimination)

`solver.solve` uses only facts and clues. It never reads the culprit field.

1. A fact is established when a clue supports it. Every clue is reachable.
2. The crime is established by its scene clue.
3. A character is cleared when an established fact puts them in another room at the crime time.
4. The case is solved when one character is left, they are placed at the scene, and their motive is established.

The verifier then checks that the solver leaves exactly the true culprit, and that
`solution_path` replays: each clue comes before the fact it supports, and the path
includes the crime, every character's presence at the crime time, and the culprit's motive.

## Verifier failure codes

`SCHEMA`, `DUPLICATE_ID`, `UNKNOWN_REF`, `TIMELINE_DUPLICATE`, `TIMELINE_TRAVEL`,
`CRIME_EVENT`, `CULPRIT_UNKNOWN`, `CULPRIT_NO_MOTIVE`, `CULPRIT_NOT_AT_SCENE`, `NOT_UNIQUE`
(someone other than the culprit had opportunity at the scene), `FACT_MALFORMED`, `FACT_FALSE`,
`CLUE_UNKNOWN_ROOM`, `DISCOVERY_MISMATCH`, `UNSOLVABLE`, `CULPRIT_CLEARED`, `PATH_INVALID`,
`LIE_NOT_DETECTABLE`.

## Fiscal

`Fiscal(spec).check_act(act, claim)` returns ACCEPT or REJECT with a reason.
A claim is a presence (who, room, time) or a motive. It must match the act's `about_fact`
in subject and time, but it may be false. Rules:

- a true claim, not a lie, by a speaker who knows the fact: ACCEPT;
- a false claim, not a lie: REJECT `CONTRADICTION`;
- a lie: ACCEPT only if the speaker planned it (`planned_lies`), else REJECT `UNPLANNED_LIE`;
- a true claim marked as a lie: REJECT `LIE_IS_TRUE`;
- a truthful claim by someone who does not know the fact: REJECT `SPEAKER_DOES_NOT_KNOW`.

The Boca (later phase) must send the structured claim with each `DialogAct`. The fiscal
does not read free text. Free text is out of scope for Fase 3.

## Batch

```
cd training
uv run python -m caso_training.world.batch --count 10000 --base-seed 0 --out-dir reports
```

Runs below 10,000 cases are labelled SAMPLE in the file name and the report.

## What the batch does and does not show

The generator builds each case to be solvable, and the verifier checks that construction
independently. A high pass rate therefore confirms that the generator and verifier agree,
not that the verifier would catch every possible error. The mutation tests
(`test_world_verifier.py`) show that specific broken cases fail with the right code:
removed evidence, a second person at the scene, impossible travel, a culprit without a
motive, an undetectable lie, a tampered proof path, and a false location.

## Not in Fase 3

- Difficulty only changes the number of suspects, false clues and extra lies. It is not yet calibrated against players.
- The Boca, the mind and the policy are not built; the fiscal only checks structured claims.
- Travel between rooms is a minimum gap of 2 minutes, not a map.
