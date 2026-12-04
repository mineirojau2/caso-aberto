// TEMPORARY: silences deprecated_member_use for this file only. The analyzer suggests
// package:material_ui, whose license is not yet recorded (CLAUDE.md, rule 4). Remove this
// line and switch the import once the license is recorded in docs/third_party.md.
// ignore_for_file: deprecated_member_use

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

void main() {
  /// Starts a new case from the home screen, which opens the briefing.
  Future<void> openBriefing(WidgetTester tester) async {
    await pumpApp(tester);
    await tester.tap(find.text('Novo caso'));
    await tester.pumpAndSettle();
    expect(find.text('Briefing do caso'), findsOneWidget);
  }

  testWidgets('shows the title, the story and the place of the case', (
    tester,
  ) async {
    await openBriefing(tester);

    expect(find.text('A Lua de Prata'), findsOneWidget);
    expect(find.text('O que aconteceu'), findsOneWidget);
    expect(find.text('Onde'), findsOneWidget);
    expect(find.text('Suspeitos'), findsOneWidget);
    expect(
      find.textContaining('sumiu da sala leste entre 23h e meia-noite'),
      findsOneWidget,
    );
    expect(
      find.text('Galeria Aurora, sala leste, segundo andar'),
      findsOneWidget,
    );
  });

  testWidgets('lists every suspect with role and description', (tester) async {
    await openBriefing(tester);

    await tester.scrollUntilVisible(find.text('Helena Duarte'), 200);
    expect(
      find.text(
        'Curadora. Organizou a exposição. Fala pouco e com precisão. Circulou pelo salão durante a inauguração.',
      ),
      findsOneWidget,
    );

    await tester.scrollUntilVisible(find.text('Renato Lima'), 200);
    expect(find.text('Renato Lima'), findsOneWidget);
    expect(
      find.text(
        'Chefe de segurança. Cuida das rondas e do painel de alarmes. Calça 42, segundo o uniforme da equipe.',
      ),
      findsOneWidget,
    );

    await tester.scrollUntilVisible(find.text('Marta Ribeiro'), 200);
    expect(
      find.text(
        'Restauradora. Cuidou da moldura da Lua de Prata. Parece sempre preocupada com dinheiro.',
      ),
      findsOneWidget,
    );
  });

  testWidgets('the bottom button replaces the briefing with the board', (
    tester,
  ) async {
    await openBriefing(tester);

    await tester.tap(find.text('Abrir quadro de investigação'));
    await tester.pumpAndSettle();

    expect(find.text('Quadro de investigação'), findsOneWidget);
    expect(find.text('Briefing do caso'), findsNothing);
  });
}
