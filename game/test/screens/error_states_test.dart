// TEMPORARY: silences deprecated_member_use for this file only. The analyzer suggests
// package:material_ui, whose license is not yet recorded (CLAUDE.md, rule 4). Remove this
// line and switch the import once the license is recorded in docs/third_party.md.
// ignore_for_file: deprecated_member_use

import 'package:flutter/material.dart';
import 'package:caso_aberto/engine/game_engine.dart';
import 'package:caso_aberto/engine/scripted_game_engine.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

void main() {
  testWidgets(
    'a failed start shows a message and keeps the home screen usable',
    (tester) async {
      await pumpApp(
        tester,
        engine: ScriptedGameEngine(latency: Duration.zero, failOnStart: true),
      );

      await tester.tap(find.text('Novo caso'));
      await tester.pumpAndSettle();
      expect(
        find.text(
          'Não foi possível concluir. Verifique o motor e tente de novo.',
        ),
        findsOneWidget,
      );
      expect(find.text('Novo caso'), findsOneWidget);
    },
  );

  testWidgets('a failed briefing load shows the error state with retry', (
    tester,
  ) async {
    await pumpApp(
      tester,
      engine: ScriptedGameEngine(latency: Duration.zero, failOnLoad: true),
    );

    await tester.tap(find.text('Novo caso'));
    await tester.pumpAndSettle();
    expect(find.text('Algo deu errado'), findsOneWidget);
    expect(find.text('Tentar de novo'), findsOneWidget);
  });

  testWidgets(
    'a failed reply keeps the typed question so the player can retry',
    (tester) async {
      final engine = ScriptedGameEngine(
        latency: Duration.zero,
        failOnAsk: true,
      );
      await tester.runAsync(() => engine.startCase(CaseDifficulty.normal));
      await pumpApp(tester, engine: engine);
      await tester.tap(find.text('Continuar investigação'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Interrogar Renato Lima'));
      await tester.pumpAndSettle();

      await tester.enterText(find.byType(TextField), 'alarme');
      await tester.tap(find.byTooltip('Enviar'));
      await tester.pumpAndSettle();
      expect(
        find.text('Não consegui a resposta. Tente de novo.'),
        findsOneWidget,
      );
      expect(find.text('alarme'), findsOneWidget);
    },
  );

  testWidgets('a failed board load shows an error state with retry', (
    tester,
  ) async {
    final engine = ScriptedGameEngine(latency: Duration.zero, failOnLoad: true);
    await tester.runAsync(() => engine.startCase(CaseDifficulty.normal));
    await pumpApp(tester, engine: engine);
    await tester.tap(find.text('Continuar investigação'));
    await tester.pumpAndSettle();

    expect(find.text('Algo deu errado'), findsOneWidget);
    expect(find.text('Não foi possível carregar o caso.'), findsOneWidget);
  });

  testWidgets('profile shows an empty state before any case is played', (
    tester,
  ) async {
    await pumpApp(tester);
    await tester.tap(find.byTooltip('Perfil do detetive'));
    await tester.pumpAndSettle();
    expect(
      find.text('Jogue seu primeiro caso para ver suas estatísticas.'),
      findsOneWidget,
    );
  });
}
