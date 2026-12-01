// TEMPORARY: silences deprecated_member_use for this file only. The analyzer suggests
// package:material_ui, whose license is not yet recorded (CLAUDE.md, rule 4). Remove this
// line and switch the import once the license is recorded in docs/third_party.md.
// ignore_for_file: deprecated_member_use

import 'package:flutter/material.dart';
import 'package:caso_aberto/app/app_settings.dart';
import 'package:caso_aberto/engine/game_engine.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

import 'package:caso_aberto/engine/scripted_game_engine.dart';

void main() {
  testWidgets('first run goes through models, microphone and profile to home', (
    tester,
  ) async {
    final settings = AppSettings(onboarded: false);
    await pumpApp(
      tester,
      engine: ScriptedGameEngine(latency: Duration.zero),
      settings: settings,
    );

    expect(find.text('Bem-vindo, detetive'), findsOneWidget);
    await tester.tap(find.widgetWithText(FilledButton, 'Continuar'));
    await tester.pumpAndSettle();

    // Model step shows the total size before downloading.
    expect(
      find.text(
        'Os modelos de voz e de conversa somam 355 MB. O download acontece só uma vez.',
      ),
      findsOneWidget,
    );
    await tester.tap(find.text('Baixar agora'));
    await tester.pumpAndSettle();
    expect(find.text('Modelos prontos'), findsOneWidget);

    await tester.tap(find.widgetWithText(FilledButton, 'Continuar'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Testar microfone'));
    await tester.pumpAndSettle();
    expect(find.text('Microfone funcionando'), findsOneWidget);

    await tester.tap(find.widgetWithText(FilledButton, 'Continuar'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Equilibrado'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, 'Começar a jogar'));
    await tester.pumpAndSettle();

    expect(find.text('Novo caso'), findsOneWidget);
    expect(settings.onboarded, isTrue);
    expect(settings.performanceProfile, PerformanceProfile.balanced);
  });

  testWidgets('skipping the microphone switches the game to text mode', (
    tester,
  ) async {
    final settings = AppSettings(onboarded: false);
    await pumpApp(tester, settings: settings);

    await tester.tap(find.widgetWithText(FilledButton, 'Continuar'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Baixar agora'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, 'Continuar'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Usar só texto'));
    await tester.pumpAndSettle();
    expect(settings.voiceMode, isFalse);
  });

  testWidgets('a failed microphone test shows an error message, not a crash', (
    tester,
  ) async {
    final settings = AppSettings(onboarded: false);
    await pumpApp(
      tester,
      engine: ScriptedGameEngine(latency: Duration.zero, micHears: false),
      settings: settings,
    );
    await tester.tap(find.widgetWithText(FilledButton, 'Continuar'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Baixar agora'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, 'Continuar'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Testar microfone'));
    await tester.pumpAndSettle();
    expect(
      find.text(
        'Não ouvi nada. Confira a permissão do microfone ou use o modo texto.',
      ),
      findsOneWidget,
    );
  });
}
