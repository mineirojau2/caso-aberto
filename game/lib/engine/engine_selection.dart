import 'game_engine.dart';

/// Picks the engine for this run: the native engine when the host answers, otherwise the
/// fallback (the scripted stand-in). Called once, in main.dart, before the app starts.
Future<GameEngine> selectEngine({
  required GameEngine native,
  required GameEngine fallback,
}) async {
  try {
    await native.info();
    return native;
  } on GameEngineException {
    return fallback;
  }
}
