import 'package:cupertino_ui/cupertino_ui.dart'
    show GlobalCupertinoLocalizations;
import 'package:flutter_localizations/flutter_localizations.dart'
    show GlobalWidgetsLocalizations;
import 'package:material_ui/material_ui.dart';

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
