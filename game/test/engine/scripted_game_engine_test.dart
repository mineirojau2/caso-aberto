import 'package:caso_aberto/engine/game_engine.dart';
import 'package:caso_aberto/engine/scripted_game_engine.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  late ScriptedGameEngine engine;

  setUp(() {
    engine = ScriptedGameEngine(latency: Duration.zero);
  });

  test(
    'a new case has three suspects and five clues, none found yet',
    () async {
      final file = await engine.startCase(CaseDifficulty.normal);
      expect(file.briefing.suspects, hasLength(3));
      expect(file.clues, hasLength(5));
      expect(file.foundClueIds, isEmpty);
      expect(file.status, CaseStatus.open);
    },
  );

  test(
    'every clue needed for a correct accusation can be found by questioning',
    () async {
      final file = await engine.startCase(CaseDifficulty.normal);
      final alarm = await engine.ask(
        caseId: file.id,
        suspectId: 'renato',
        text: 'O que aconteceu com o alarme do corredor?',
      );
      expect(alarm.newClue?.id, 'alarme');

      final taxi = await engine.ask(
        caseId: file.id,
        suspectId: 'marta',
        text: 'Você viu o Renato sair?',
      );
      expect(taxi.newClue?.id, 'taxi');

      final footprint = await engine.ask(
        caseId: file.id,
        suspectId: 'marta',
        text: 'Onde você estava de noite?',
      );
      expect(footprint.newClue?.id, 'pegada');
    },
  );

  test('a lie is recorded when a suspect says it, and revealed after the accusation', () async {
    final file = await engine.startCase(CaseDifficulty.normal);
    await engine.ask(
      caseId: file.id,
      suspectId: 'renato',
      text: 'Onde você estava na noite?',
    );
    final verdict = await engine.accuse(
      caseId: file.id,
      suspectId: 'helena',
      clueIds: const [],
    );
    expect(verdict.correct, isFalse);
    expect(verdict.status, CaseStatus.wrongAccusation);

    final reveal = await engine.reveal(file.id);
    expect(reveal.culpritId, 'renato');
    expect(reveal.lies.map((l) => l.suspectId), ['renato']);
    expect(reveal.missedClueIds, containsAll(['alarme', 'taxi', 'pegada']));
  });

  test(
    'accusing the culprit without all required clues is still wrong',
    () async {
      final file = await engine.startCase(CaseDifficulty.normal);
      await engine.ask(caseId: file.id, suspectId: 'renato', text: 'alarme');
      await engine.ask(
        caseId: file.id,
        suspectId: 'marta',
        text: 'Renato táxi',
      );

      final verdict = await engine.accuse(
        caseId: file.id,
        suspectId: 'renato',
        clueIds: const ['alarme', 'taxi'],
      );
      expect(verdict.correct, isFalse);
    },
  );

  test('the correct accusation solves the case', () async {
    final file = await engine.startCase(CaseDifficulty.normal);
    await engine.ask(caseId: file.id, suspectId: 'renato', text: 'alarme');
    await engine.ask(caseId: file.id, suspectId: 'marta', text: 'Renato táxi');
    await engine.ask(caseId: file.id, suspectId: 'marta', text: 'Onde estava?');

    final verdict = await engine.accuse(
      caseId: file.id,
      suspectId: 'renato',
      clueIds: const ['alarme', 'taxi', 'pegada'],
    );
    expect(verdict.correct, isTrue);
    expect(verdict.status, CaseStatus.solved);
  });

  test('reveal before accusation is an error', () async {
    final file = await engine.startCase(CaseDifficulty.normal);
    expect(() => engine.reveal(file.id), throwsA(isA<GameEngineException>()));
  });

  test('a closed case cannot be questioned again', () async {
    final file = await engine.startCase(CaseDifficulty.normal);
    await engine.accuse(caseId: file.id, suspectId: 'marta', clueIds: const []);
    expect(
      () => engine.ask(caseId: file.id, suspectId: 'renato', text: 'alarme'),
      throwsA(isA<GameEngineException>()),
    );
  });

  test('profile counts cases and accusations; deleting learning data keeps history', () async {
    final file = await engine.startCase(CaseDifficulty.normal);
    await engine.accuse(caseId: file.id, suspectId: 'marta', clueIds: const []);

    var profile = await engine.profile();
    expect(profile.casesPlayed, 1);
    expect(profile.accusations, 1);
    expect(profile.correctAccusations, 0);

    await engine.deleteLearningData();
    final history = await engine.listCases();
    expect(history, hasLength(1));
    expect(history.single.status, CaseStatus.wrongAccusation);
  });

  test('a missing case throws a GameEngineException', () async {
    expect(() => engine.loadCase('nope'), throwsA(isA<GameEngineException>()));
  });
}
