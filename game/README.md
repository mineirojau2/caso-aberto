# Caso Aberto (Flutter)

The investigation game. It runs on the Imaginariun engine (see `docs/architecture.md`).

**Status (Phase 9, UI on a scripted engine):** all nine screens exist and are covered by widget tests. The game talks to the engine only through `GameEngine` (`lib/engine/game_engine.dart`). The app currently runs `ScriptedGameEngine`, which plays one fixed, fair case from a script. Nothing here has run on a device yet, and no latency, model size or performance number is measured.

## Run and check

```bash
cd game
flutter pub get      # also regenerates lib/l10n/app_localizations.dart from lib/l10n/*.arb
flutter analyze
flutter test
flutter run          # Android device or emulator
```

## Layout

- `lib/main.dart`: entry point. Swap `ScriptedGameEngine` for the real engine here.
- `lib/app/`: app root, theme, settings (`AppSettings`) and the `AppServices` inherited widget.
- `lib/engine/`: the `GameEngine` interface and the scripted implementation.
- `lib/screens/`: onboarding, home, briefing, board, interrogation, accusation, reveal, profile, settings.
- `lib/widgets/states.dart`: loading, error, empty and `AsyncView` (used by every screen that loads data).
- `lib/l10n/`: ARB files for Portuguese (template), English and Spanish.
- `test/`: engine unit tests and widget tests for the screens and the full case flow.

## Languages

The UI is in Portuguese (default), English and Spanish. Case content (briefing, suspects, replies) is in Portuguese for now. The engine will generate it in the selected language later.

## Accessibility

Captions can stay on, and a text-only mode is available. Suspect replies can be hidden as audio until tapped. Font scale runs from 85% to 200%. Controls have labels, and new suspect replies are announced as live regions. Colours are chosen for WCAG AA contrast on the dark theme. Screen reader behaviour has not been tested on a device yet.
