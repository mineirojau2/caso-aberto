import 'package:flutter/widgets.dart';

import '../engine/game_engine.dart';
import 'app_settings.dart';

/// Gives every screen the engine and the settings without a state library.
class AppServices extends InheritedWidget {
  const AppServices({
    super.key,
    required this.engine,
    required this.settings,
    required super.child,
  });

  final GameEngine engine;
  final AppSettings settings;

  static AppServices of(BuildContext context) {
    final services = context.dependOnInheritedWidgetOfExactType<AppServices>();
    assert(services != null, 'AppServices not found in widget tree');
    return services!;
  }

  @override
  bool updateShouldNotify(AppServices oldWidget) =>
      engine != oldWidget.engine || settings != oldWidget.settings;
}
