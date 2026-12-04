// TEMPORARY: silences deprecated_member_use for this file only. The analyzer suggests
// package:material_ui, whose license is not yet recorded (CLAUDE.md, rule 4). Remove this
// line and switch the import once the license is recorded in docs/third_party.md.
// ignore_for_file: deprecated_member_use

import 'package:flutter/material.dart';

import 'app/app.dart';
import 'app/app_settings.dart';
import 'engine/engine_selection.dart';
import 'engine/native_game_engine.dart';
import 'engine/scripted_game_engine.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  // The Android engine (Pigeon, see pigeons/engine_api.dart) runs when the host answers. Anywhere
  // else, or if the host is missing, the scripted stand-in runs. Tests use the scripted engine.
  final engine = await selectEngine(
    native: NativeGameEngine(),
    fallback: ScriptedGameEngine(),
  );
  runApp(CasoApp(engine: engine, settings: AppSettings()));
}
