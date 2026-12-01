// TEMPORARY: silences deprecated_member_use for this file only. The analyzer suggests
// package:material_ui, whose license is not yet recorded (CLAUDE.md, rule 4). Remove this
// line and switch the import once the license is recorded in docs/third_party.md.
// ignore_for_file: deprecated_member_use

import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter/material.dart';

import '../engine/game_engine.dart';

import '../l10n/app_localizations.dart';

import '../screens/home_screen.dart';
import '../screens/onboarding_screen.dart';
import 'app_services.dart';
import 'app_settings.dart';
import 'theme.dart';

class CasoApp extends StatelessWidget {
  const CasoApp({super.key, required this.engine, required this.settings});

  final GameEngine engine;
  final AppSettings settings;

  @override
  Widget build(BuildContext context) {
    return AppServices(
      engine: engine,
      settings: settings,
      child: ListenableBuilder(
        listenable: settings,
        builder: (context, _) {
          return MaterialApp(
            debugShowCheckedModeBanner: false,
            onGenerateTitle: (context) => AppLocalizations.of(context).appTitle,
            theme: casoTheme(Brightness.light),
            darkTheme: casoTheme(Brightness.dark),
            themeMode: ThemeMode.dark,
            locale: settings.locale,
            supportedLocales: AppSettings.supportedLocales,
            localizationsDelegates: [
              AppLocalizations.delegate,
              GlobalMaterialLocalizations.delegate,
              GlobalCupertinoLocalizations.delegate,
              GlobalWidgetsLocalizations.delegate,
            ],
            builder: (context, child) {
              // The font size setting scales all text, including the
              // interrogation transcript.
              final media = MediaQuery.of(context);
              return MediaQuery(
                data: media.copyWith(
                  textScaler: TextScaler.linear(settings.fontScale),
                ),
                child: child!,
              );
            },
            home: settings.onboarded
                ? const HomeScreen()
                : const OnboardingScreen(),
          );
        },
      ),
    );
  }
}
