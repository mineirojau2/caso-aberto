// TEMPORARY: silences deprecated_member_use for this file only. The analyzer suggests
// package:material_ui, whose license is not yet recorded (CLAUDE.md, rule 4). Remove this
// line and switch the import once the license is recorded in docs/third_party.md.
// ignore_for_file: deprecated_member_use

import 'package:caso_aberto/app/app_settings.dart';
import 'package:caso_aberto/engine/game_engine.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

void main() {
  testWidgets('switching the app language to English relabels the screens', (
    tester,
  ) async {
    await pumpApp(tester);
    await tester.tap(find.byTooltip('Configurações'));
    await tester.pumpAndSettle();
    expect(find.text('Configurações'), findsOneWidget);

    await tester.tap(find.text('English'));
    await tester.pumpAndSettle();
    expect(find.text('Settings'), findsOneWidget);
  });

  testWidgets('Spanish labels are available too', (tester) async {
    await pumpApp(tester);
    await tester.tap(find.byTooltip('Configurações'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Español'));
    await tester.pumpAndSettle();
    expect(find.text('Configuración'), findsOneWidget);
  });

  testWidgets('deleting learning data asks first, then confirms', (
    tester,
  ) async {
    await pumpApp(tester);
    await tester.tap(find.byTooltip('Configurações'));
    await tester.pumpAndSettle();

    await tester.scrollUntilVisible(
      find.text('Apagar dados de aprendizado'),
      200,
    );
    await tester.tap(find.text('Apagar dados de aprendizado'));
    await tester.pumpAndSettle();
    expect(
      find.text(
        'Apagar tudo o que os suspeitos aprenderam sobre você? Não dá para desfazer.',
      ),
      findsOneWidget,
    );

    await tester.tap(
      find.widgetWithText(FilledButton, 'Apagar dados de aprendizado'),
    );
    await tester.pumpAndSettle();
    expect(find.text('Dados de aprendizado apagados'), findsOneWidget);
  });

  testWidgets('font size and difficulty changes apply to settings', (
    tester,
  ) async {
    final settings = AppSettings(onboarded: true);
    await pumpApp(tester, settings: settings);
    await tester.tap(find.byTooltip('Configurações'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Difícil'));
    await tester.pumpAndSettle();
    expect(settings.difficulty, CaseDifficulty.hard);

    settings.setFontScale(10);
    expect(settings.fontScale, AppSettings.maxFontScale);
    settings.setFontScale(0);
    expect(settings.fontScale, AppSettings.minFontScale);
  });

  testWidgets('a font scale of 2x is applied to text across the app', (
    tester,
  ) async {
    final settings = AppSettings(onboarded: true, fontScale: 2.0);
    await pumpApp(tester, settings: settings);
    final context = tester.element(find.text('Novo caso'));
    expect(MediaQuery.textScalerOf(context).scale(10), 20);
  });
}
