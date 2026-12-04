// TEMPORARY: silences deprecated_member_use for this file only. The analyzer suggests
// package:material_ui, whose license is not yet recorded (CLAUDE.md, rule 4). Remove this
// line and switch the import once the license is recorded in docs/third_party.md.
// ignore_for_file: deprecated_member_use

import 'package:caso_aberto/engine/game_engine.dart';
import 'package:caso_aberto/engine/scripted_game_engine.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

void main() {
  /// Opens the interrogation of Renato Lima for the case in [engine].
  Future<void> openInterrogation(
    WidgetTester tester,
    ScriptedGameEngine engine,
  ) async {
    await pumpApp(tester, engine: engine);
    await tester.tap(find.text('Continuar investigação'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Interrogar Renato Lima'));
    await tester.pumpAndSettle();
    expect(find.text('Interrogatório: Renato Lima'), findsOneWidget);
  }

  String fieldText(WidgetTester tester) {
    return tester.widget<TextField>(find.byType(TextField)).controller!.text;
  }

  /// An engine with a case started and nothing asked yet.
  Future<ScriptedGameEngine> freshEngine(
    WidgetTester tester, {
    bool failOnAsk = false,
  }) async {
    final engine = ScriptedGameEngine(
      latency: Duration.zero,
      failOnAsk: failOnAsk,
    );
    // Real timers only run outside the fake clock of testWidgets.
    await tester.runAsync(() => engine.startCase(CaseDifficulty.normal));
    return engine;
  }

  testWidgets('a new interrogation is idle with an empty transcript', (
    tester,
  ) async {
    await openInterrogation(tester, await freshEngine(tester));

    expect(find.text('Chefe de segurança'), findsWidgets);
    expect(find.text('Pronto para ouvir'), findsOneWidget);
    expect(
      find.text('Comece perguntando algo ao suspeito.'),
      findsOneWidget,
    );
  });

  testWidgets('sending an empty question does nothing', (tester) async {
    await openInterrogation(tester, await freshEngine(tester));

    await tester.tap(find.byTooltip('Enviar'));
    await tester.pumpAndSettle();

    expect(
      find.text('Comece perguntando algo ao suspeito.'),
      findsOneWidget,
    );
    expect(find.text('Você'), findsNothing);
  });

  testWidgets('a sent question clears the input and enters the log', (
    tester,
  ) async {
    await openInterrogation(tester, await freshEngine(tester));

    await tester.enterText(find.byType(TextField), 'Onde você estava?');
    await tester.tap(find.byTooltip('Enviar'));
    await tester.pumpAndSettle();

    expect(fieldText(tester), isEmpty);
    expect(find.text('Onde você estava?'), findsOneWidget);
    expect(find.text('Você'), findsOneWidget);
    expect(
      find.text('Comece perguntando algo ao suspeito.'),
      findsNothing,
    );
  });

  testWidgets(
    'a failed reply keeps the question in the field and shows the error',
    (tester) async {
      await openInterrogation(
        tester,
        await freshEngine(tester, failOnAsk: true),
      );

      await tester.enterText(find.byType(TextField), 'Onde você estava?');
      await tester.tap(find.byTooltip('Enviar'));
      await tester.pumpAndSettle();

      expect(
        find.text('Não consegui a resposta. Tente de novo.'),
        findsOneWidget,
      );
      expect(fieldText(tester), 'Onde você estava?');
      expect(find.text('Você'), findsNothing);
    },
  );

  testWidgets('showing a clue with none found explains why', (tester) async {
    await openInterrogation(tester, await freshEngine(tester));

    await tester.tap(find.text('Mostrar pista'));
    await tester.pumpAndSettle();

    expect(
      find.text('Você ainda não tem pistas para mostrar.'),
      findsOneWidget,
    );
    expect(find.text('Qual pista mostrar?'), findsNothing);
  });

  testWidgets(
    'showing a found clue makes the suspect answer and logs the clue',
    (tester) async {
      final engine = ScriptedGameEngine(latency: Duration.zero);
      // Real timers only run outside the fake clock of testWidgets.
      await tester.runAsync(() async {
        final file = await engine.startCase(CaseDifficulty.normal);
        await engine.ask(caseId: file.id, suspectId: 'renato', text: 'alarme');
      });
      await openInterrogation(tester, engine);

      await tester.tap(find.text('Mostrar pista'));
      await tester.pumpAndSettle();
      expect(find.text('Qual pista mostrar?'), findsOneWidget);

      final sheet = find.byType(BottomSheet);
      await tester.tap(
        find.descendant(of: sheet, matching: find.text('Registro do alarme')),
      );
      await tester.pumpAndSettle();

      expect(find.text('Mostrei: Registro do alarme'), findsOneWidget);
      expect(
        find.text('O painel deve estar com defeito. Eu fiz a ronda.'),
        findsOneWidget,
      );
      expect(find.text('Tom aparente: irritado'), findsOneWidget);
    },
  );
}
