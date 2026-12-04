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
  /// Opens the accusation screen of a case that already has [askAboutAlarm]
  /// answered, so the player has found the alarm clue.
  Future<void> openAccusation(
    WidgetTester tester, {
    bool askAboutAlarm = false,
  }) async {
    final engine = ScriptedGameEngine(latency: Duration.zero);
    // Real timers only run outside the fake clock of testWidgets.
    await tester.runAsync(() async {
      final file = await engine.startCase(CaseDifficulty.normal);
      if (askAboutAlarm) {
        await engine.ask(caseId: file.id, suspectId: 'renato', text: 'alarme');
      }
    });

    await pumpApp(tester, engine: engine);
    await tester.tap(find.text('Continuar investigação'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Fazer acusação'));
    await tester.pumpAndSettle();
    expect(find.text('Quem é o culpado?'), findsOneWidget);
  }

  FilledButton confirmButton(WidgetTester tester) {
    return tester.widget<FilledButton>(
      find.widgetWithText(FilledButton, 'Confirmar acusação'),
    );
  }

  testWidgets('shows the warning and the empty clue list at the start', (
    tester,
  ) async {
    await openAccusation(tester);

    expect(
      find.text(
        'Uma acusação errada encerra o caso. Confira as pistas antes de confirmar.',
      ),
      findsOneWidget,
    );
    expect(find.text('Quais pistas provam isso?'), findsOneWidget);
    expect(find.text('Você ainda não tem pistas.'), findsOneWidget);
  });

  testWidgets('confirm stays disabled until a suspect is chosen', (
    tester,
  ) async {
    await openAccusation(tester, askAboutAlarm: true);

    expect(confirmButton(tester).onPressed, isNull);

    await tester.tap(find.text('Marta Ribeiro'));
    await tester.pumpAndSettle();
    expect(confirmButton(tester).onPressed, isNotNull);
    expect(find.byIcon(Icons.check), findsOneWidget);

    // Choosing another suspect moves the mark instead of adding a second one.
    await tester.tap(find.text('Helena Duarte'));
    await tester.pumpAndSettle();
    expect(find.byIcon(Icons.check), findsOneWidget);
    expect(confirmButton(tester).onPressed, isNotNull);
  });

  testWidgets('the clue counter follows the clues the player ticks', (
    tester,
  ) async {
    await openAccusation(tester, askAboutAlarm: true);

    expect(find.text('Nenhuma pista selecionada'), findsOneWidget);

    await tester.tap(find.text('Registro do alarme'));
    await tester.pumpAndSettle();
    expect(find.text('1 pista selecionada'), findsOneWidget);
    expect(find.text('Nenhuma pista selecionada'), findsNothing);

    await tester.tap(find.text('Registro do alarme'));
    await tester.pumpAndSettle();
    expect(find.text('Nenhuma pista selecionada'), findsOneWidget);
  });

  testWidgets(
    'the right suspect with a missing clue is still a wrong accusation',
    (tester) async {
      await openAccusation(tester, askAboutAlarm: true);

      await tester.tap(find.text('Renato Lima'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Registro do alarme'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Confirmar acusação'));
      await tester.pumpAndSettle();

      expect(find.text('Não foi dessa vez'), findsOneWidget);
      expect(find.text('Você acertou'), findsNothing);
    },
  );
}
