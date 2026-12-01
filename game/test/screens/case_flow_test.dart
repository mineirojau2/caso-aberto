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
  testWidgets('empty history on first launch', (tester) async {
    await pumpApp(tester);
    expect(find.text('Nenhum caso ainda'), findsOneWidget);
    expect(find.text('Nenhum caso em andamento.'), findsOneWidget);
  });

  testWidgets('new case opens the briefing, then the board with suspects', (
    tester,
  ) async {
    await pumpApp(tester);

    await tester.tap(find.text('Novo caso'));
    await tester.pumpAndSettle();
    expect(find.text('Briefing do caso'), findsOneWidget);
    expect(find.text('A Lua de Prata'), findsOneWidget);
    expect(find.text('Renato Lima'), findsOneWidget);

    await tester.tap(find.text('Abrir quadro de investigação'));
    await tester.pumpAndSettle();
    expect(find.text('Quadro de investigação'), findsOneWidget);
    expect(find.text('Interrogar Renato Lima'), findsOneWidget);
  });

  testWidgets('clues tab shows an empty state until a clue is found', (
    tester,
  ) async {
    await pumpApp(tester);
    await tester.tap(find.text('Novo caso'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Abrir quadro de investigação'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Pistas'));
    await tester.pumpAndSettle();
    expect(
      find.text('Nenhuma pista ainda. Interrogue os suspeitos para descobrir.'),
      findsOneWidget,
    );
  });

  testWidgets('questioning a suspect shows the reply, tone and a new clue', (
    tester,
  ) async {
    await pumpApp(tester);
    await tester.tap(find.text('Novo caso'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Abrir quadro de investigação'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Interrogar Renato Lima'));
    await tester.pumpAndSettle();
    expect(find.text('Interrogatório: Renato Lima'), findsOneWidget);
    expect(find.text('Pronto para ouvir'), findsOneWidget);

    await tester.enterText(find.byType(TextField), 'O que houve com o alarme?');
    await tester.tap(find.byTooltip('Enviar'));
    await tester.pumpAndSettle();

    expect(
      find.text(
        'Fiz a ronda às 23h e o alarme estava normal. Se o painel marcou outra coisa, o erro é dele.',
      ),
      findsOneWidget,
    );
    expect(find.text('Tom aparente: irritado'), findsOneWidget);
    expect(find.text('O que houve com o alarme?'), findsOneWidget);
    // The clue unlocked by the answer is announced as a snackbar.
    expect(find.text('Nova pista: Registro do alarme'), findsOneWidget);
  });

  testWidgets('text mode hides the microphone button', (tester) async {
    await pumpApp(tester);
    await tester.tap(find.text('Novo caso'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Abrir quadro de investigação'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Interrogar Renato Lima'));
    await tester.pumpAndSettle();

    expect(find.text('Falar'), findsOneWidget);
    await tester.tap(find.text('Modo texto'));
    await tester.pumpAndSettle();
    expect(find.text('Falar'), findsNothing);
  });

  testWidgets(
    'with captions off in voice mode, a reply is audio until the player taps it',
    (tester) async {
      await pumpApp(tester);
      await tester.tap(find.text('Novo caso'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Abrir quadro de investigação'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Interrogar Renato Lima'));
      await tester.pumpAndSettle();

      await tester.tap(find.text('Legendas'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField), 'Onde você estava?');
      await tester.tap(find.byTooltip('Enviar'));
      await tester.pumpAndSettle();

      expect(
        find.textContaining('Resposta em áudio. Toque para ler.'),
        findsOneWidget,
      );
      expect(
        find.text('Fiquei na portaria o tempo todo, como sempre.'),
        findsNothing,
      );

      await tester.tap(
        find.textContaining('Resposta em áudio. Toque para ler.'),
      );
      await tester.pumpAndSettle();
      expect(
        find.text('Fiquei na portaria o tempo todo, como sempre.'),
        findsOneWidget,
      );
    },
  );

  testWidgets('microphone: tap to speak, tap to send, reply appears', (
    tester,
  ) async {
    await pumpApp(tester);
    await tester.tap(find.text('Novo caso'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Abrir quadro de investigação'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Interrogar Renato Lima'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Falar'));
    await tester.pumpAndSettle();
    expect(find.text('Ouvindo você'), findsOneWidget);

    await tester.tap(find.text('Parar e enviar'));
    await tester.pumpAndSettle();
    expect(
      find.text(
        'Fiz a ronda às 23h e o alarme estava normal. Se o painel marcou outra coisa, o erro é dele.',
      ),
      findsOneWidget,
    );
  });

  testWidgets(
    'full case: question, accuse the culprit with the right clues, reveal',
    (tester) async {
      final engine = ScriptedGameEngine(latency: Duration.zero);
      // Real timers only run outside the fake clock of testWidgets.
      await tester.runAsync(() async {
        final file = await engine.startCase(CaseDifficulty.normal);
        await engine.ask(caseId: file.id, suspectId: 'renato', text: 'alarme');
        await engine.ask(
          caseId: file.id,
          suspectId: 'marta',
          text: 'Renato táxi',
        );
        await engine.ask(
          caseId: file.id,
          suspectId: 'marta',
          text: 'onde estava?',
        );
      });

      await pumpApp(tester, engine: engine);
      await tester.tap(find.text('Continuar investigação'));
      await tester.pumpAndSettle();

      await tester.tap(find.text('Fazer acusação'));
      await tester.pumpAndSettle();
      expect(find.text('Quem é o culpado?'), findsOneWidget);

      await tester.tap(find.text('Renato Lima'));
      await tester.pumpAndSettle();
      await tapText(tester, 'Registro do alarme');
      await tapText(tester, 'Recibo de táxi');
      await tapText(tester, 'Pegada no piso');
      await tester.pumpAndSettle();
      expect(find.text('3 pistas selecionadas'), findsOneWidget);

      await tester.tap(find.text('Confirmar acusação'));
      await tester.pumpAndSettle();

      expect(find.text('Você acertou'), findsOneWidget);
      // The reveal is a lazy list, so sections below the fold are built on scroll.
      await tester.scrollUntilVisible(
        find.text('Pistas que você deixou passar'),
        200,
      );
      await tester.pumpAndSettle();
      expect(
        find.text('Você não deixou passar nenhuma pista essencial.'),
        findsOneWidget,
      );
      await tester.scrollUntilVisible(find.text('Todas as mentiras'), 200);
      await tester.pumpAndSettle();
      expect(find.text('Renato Lima disse:'), findsOneWidget);
      expect(
        find.text(
          '"Fiz a ronda às 23h e o alarme estava normal. Se o painel marcou outra coisa, o erro é dele."',
        ),
        findsOneWidget,
      );
    },
  );

  testWidgets('wrong accusation shows the wrong verdict and the missed clues', (
    tester,
  ) async {
    final engine = ScriptedGameEngine(latency: Duration.zero);
    await tester.runAsync(() async {
      final file = await engine.startCase(CaseDifficulty.normal);
      await engine.ask(caseId: file.id, suspectId: 'renato', text: 'alarme');
    });

    await pumpApp(tester, engine: engine);
    await tester.tap(find.text('Continuar investigação'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Fazer acusação'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Helena Duarte'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Confirmar acusação'));
    await tester.pumpAndSettle();

    expect(find.text('Não foi dessa vez'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('Recibo de táxi'), 200);
    await tester.pumpAndSettle();
    expect(find.text('Recibo de táxi'), findsOneWidget);
    expect(find.text('Pegada no piso'), findsOneWidget);
  });
}
