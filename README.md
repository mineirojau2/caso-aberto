# Caso Aberto and Imaginarium

Monorepo for the Imaginarium engine (offline voice characters for Android) and the Caso Aberto detective game.

**Status:** see [docs/STATUS.md](docs/STATUS.md).

## Layout

- `engine/`: Android SDK in Kotlin and C++ (added on the developer PC, see docs/STATUS.md)
- `game/`: Flutter app (added on the developer PC)
- `training/`: Python for data, distillation, RL, voice and export
- `schemas/`: data contracts (source of truth)
- `bench/`: device measurement bench
- `docs/`: status, architecture, licenses, device lab, metrics, decisions

## Commands

```
make help
make setup
make lint
make test
```

Python tests run with `uv`. Android and Flutter targets say what is missing when their tools are not installed.

## Licenses

Every component is listed in [docs/third_party.md](docs/third_party.md).
