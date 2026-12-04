# ADR 0002: Game UI behind a `GameEngine` interface

**Status:** accepted for Phase 9 (pending founder review).

**Decision:** the Flutter game depends only on an abstract `GameEngine` (`game/lib/engine/game_engine.dart`). Phase 9 ships `ScriptedGameEngine`, a deterministic mock that plays one fixed case from keyword rules. The real engine will plug in behind the same interface through Pigeon or FFI, with no change to the screens.

**Why:** the engine is not ready for Flutter yet, and the screens, i18n, accessibility and states can be built and tested now. Widget tests run on the scripted engine without models, a microphone or a device.

**Consequences:**
- Everything the scripted engine returns (latency, model sizes, the case itself) is a placeholder. Nothing in it is a measurement. CLAUDE.md rule 1 applies: no device numbers come from this build.
- Settings and the learning profile are held in memory. Persistence waits for the real storage layer.
- The `GameEngine` contract is the Dart side of the engine API. Changing it needs the same review as a schema change (CLAUDE.md section 6).
