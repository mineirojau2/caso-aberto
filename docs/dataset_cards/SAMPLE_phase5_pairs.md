# Dataset card: SAMPLE Phase 5 pipeline pairs

Marker: `SAMPLE`. This card reports a pipeline test. It is not a training result.

## Origin

- Cases: Phase 3 generator, seeds 0 to 4, verifier pass rate 5 of 5 (none skipped).
- Teacher: `fixture`, which echoes each act's content back. It is not a model and has no licence in the sense of rule 3. It exists so the pipeline can run in tests.
- Teacher approval: none needed for the fixture; no real teacher is approved (see `docs/third_party.md`).
- Generation RNG seed: 5. Files: `training/reports/SAMPLE_phase5_pairs.jsonl`, `SAMPLE_phase5_pairs_stats.json`, `SAMPLE_phase5_sft.jsonl`.

## Size and filters

| Item | Value |
| --- | --- |
| Pairs generated | 21 |
| Pairs accepted | 21 (pass rate 1.00, by construction) |
| Rejections by reason | none |
| SFT records written | 21 |

The pass rate is 1.00 because the fixture repeats the act's content, which the filters check by design. It says nothing about a real teacher.

## Limits

- Lexical fact check only (rooms and times), not meaning or negation (ADR 0009).
- Character sheets come from placeholder pools.
- Human review: pending. No line has been reviewed by a person.

## Reproduce

```
cd training && python -m caso_training.data_gen.pipeline --seeds 0-4 --teacher fixture --out reports
```
