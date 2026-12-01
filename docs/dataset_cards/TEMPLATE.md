# Dataset card: <name>

Marker: `SAMPLE`, `SYNTHETIC` or `FULL`. A SAMPLE card reports the pipeline only, not a result.

## Origin

- Cases: Phase 3 generator, seeds `<range>`, verifier pass rate `<value>`.
- Teacher: `<name>`, pinned revision `<commit>`, licence `<licence>` (rows in `docs/third_party.md`).
- Teacher approval: `<founder approval reference or "none">`.
- Pipeline commit: `<short hash>`. Generation RNG seed: `<value>`.

## Size and filters

| Item | Value |
| --- | --- |
| Pairs generated | `<n>` |
| Pairs accepted | `<n>` (`<pass rate>`) |
| Rejections by reason | `<reason: count>` |
| SFT records written | `<n>` |

Filters: fiscal decision on the act, `check_reply` (rooms, times, length, persona), minimum words, secret leak check (see `training/caso_training/data_gen/filters.py`).

## Limits

- The fact check is a lexical check of rooms and times, not a check of meaning or negation (ADR 0009).
- Character sheets come from placeholder pools (`data_gen/sheets.py`), not from Fase 7 character work.
- Human review: `<pending or reviewed, n lines, reviewer>`.

## Reproduce

```
cd training && python -m caso_training.data_gen.pipeline --seeds <range> --teacher <name> --out reports
```
