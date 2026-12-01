import 'package:material_ui/material_ui.dart';

import 'app/app.dart';
import 'app/app_settings.dart';
import 'engine/scripted_game_engine.dart';

void main() {
  // The scripted engine stands in for the real one until the Imaginariun
  // bindings (Pigeon or FFI) exist. Swap it here and nowhere else.
  runApp(CasoApp(engine: ScriptedGameEngine(), settings: AppSettings()));
}
