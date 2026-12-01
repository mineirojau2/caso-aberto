// TEMPORARY: silences deprecated_member_use for this file only. The analyzer suggests
// package:material_ui, whose license is not yet recorded (CLAUDE.md, rule 4). Remove this
// line and switch the import once the license is recorded in docs/third_party.md.
// ignore_for_file: deprecated_member_use

import 'package:flutter/material.dart';

import 'app/app.dart';
import 'app/app_settings.dart';
import 'engine/scripted_game_engine.dart';

void main() {
  // The scripted engine stands in for the real one until the Imaginariun
  // bindings (Pigeon or FFI) exist. Swap it here and nowhere else.
  runApp(CasoApp(engine: ScriptedGameEngine(), settings: AppSettings()));
}
