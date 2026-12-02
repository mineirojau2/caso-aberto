import 'package:flutter/widgets.dart';

import '../engine/game_engine.dart';

/// User preferences. Held in memory for now; persistence arrives with the
/// real storage layer.
class AppSettings extends ChangeNotifier {
  AppSettings({
    Locale? locale,
    this.voiceMode = true,
    this.captionsAlwaysOn = true,
    this.fontScale = 1.0,
    this.difficulty = CaseDifficulty.normal,
    this.performanceProfile = PerformanceProfile.automatic,
    this.telemetryOptIn = false,
    this.onboarded = false,
  }) : _locale = locale ?? const Locale('pt');

  /// Supported languages. Portuguese is the default and the content language.
  static const supportedLocales = [Locale('pt'), Locale('en'), Locale('es')];

  static const minFontScale = 0.85;
  static const maxFontScale = 2.0;

  Locale _locale;
  bool voiceMode;
  bool captionsAlwaysOn;
  double fontScale;
  CaseDifficulty difficulty;
  PerformanceProfile performanceProfile;
  bool telemetryOptIn;
  bool onboarded;

  Locale get locale => _locale;

  /// Changes a setting and notifies listeners. Unsupported locales are ignored.
  void setLocale(Locale value) {
    if (!supportedLocales.contains(value)) return;
    _locale = value;
    notifyListeners();
  }

  void setFontScale(double value) {
    fontScale = value.clamp(minFontScale, maxFontScale);
    notifyListeners();
  }

  void changed(VoidCallback change) {
    change();
    notifyListeners();
  }
}
