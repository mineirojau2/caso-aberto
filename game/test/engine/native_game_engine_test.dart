import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:caso_aberto/engine/engine_selection.dart';
import 'package:caso_aberto/engine/game_engine.dart';
import 'package:caso_aberto/engine/native/engine_api.g.dart';
import 'package:caso_aberto/engine/native_game_engine.dart';
import 'package:caso_aberto/engine/scripted_game_engine.dart';

/// Host double: each method returns a canned value, or throws when [failWith] is set.
class FakeHost extends GameHostApi {
  FakeHost({this.failWith, this.bocaOnDevice = false});

  final PlatformException? failWith;
  final bool bocaOnDevice;
  String? lastAskSuspect;
  String? lastAccuseSuspect;

  void _maybeFail() {
    if (failWith != null) throw failWith!;
  }

  @override
  Future<EngineInfoMsg> engineInfo() async {
    _maybeFail();
    return EngineInfoMsg(
      bocaOnDevice: bocaOnDevice,
      bocaName: bocaOnDevice ? 'Qwen2.5-0.5B-Instruct Q4_K_M' : 'modo controle',
    );
  }

  @override
  Future<List<ModelStatusMsg>> modelStatus() async {
    _maybeFail();
    return [ModelStatusMsg(id: 'boca', sizeMb: 400, installed: bocaOnDevice)];
  }

  @override
  Future<List<CaseSummaryMsg>> listCases() async {
    _maybeFail();
    return [CaseSummaryMsg(id: 'seed00003', title: 'Caso', status: 'open')];
  }

  @override
  Future<CaseSummaryMsg?> currentCase() async {
    _maybeFail();
    return CaseSummaryMsg(id: 'seed00003', title: 'Caso', status: 'open');
  }

  @override
  Future<CaseMsg> startCase(String difficulty) async {
    _maybeFail();
    return _case();
  }

  @override
  Future<CaseMsg> loadCase(String caseId) async {
    _maybeFail();
    return _case();
  }

  @override
  Future<TranscriptLineMsg> ask(String caseId, String suspectId, String text) async {
    _maybeFail();
    lastAskSuspect = suspectId;
    return TranscriptLineMsg(fromPlayer: false, text: 'Eu estava na cozinha.', emotion: 'neutral');
  }

  @override
  Future<VerdictMsg> accuse(String caseId, String suspectId) async {
    _maybeFail();
    lastAccuseSuspect = suspectId;
    return VerdictMsg(correct: suspectId == 'celia', status: suspectId == 'celia' ? 'solved' : 'wrongAccusation');
  }

  @override
  Future<RevealMsg> reveal(String caseId) async {
    _maybeFail();
    return RevealMsg(
      culpritId: 'celia',
      solution: 'Célia pegou a chave.',
      deductionChain: ['A chave sumiu às 20h.'],
      lies: [LieMsg(suspectId: 'lia', said: 'Eu estava na cozinha.', truth: 'Lia estava na biblioteca.')],
    );
  }

  @override
  Future<ProfileMsg> profile() async {
    _maybeFail();
    return ProfileMsg(casesPlayed: 1, casesSolved: 0, accusations: 1, correctAccusations: 0);
  }

  @override
  Future<void> deleteLearningData() async => _maybeFail();

  static CaseMsg _case() => CaseMsg(
    id: 'seed00003',
    title: 'Pensão',
    what: 'Uma chave sumiu.',
    where: 'Pensão, 4 cômodos',
    suspects: [
      SuspectMsg(id: 'lia', name: 'Lia', role: 'hóspede', description: 'hóspede'),
    ],
    transcripts: {
      'lia': [
        TranscriptLineMsg(fromPlayer: true, text: 'Onde você estava às 20:10?'),
        TranscriptLineMsg(fromPlayer: false, text: 'Eu estava na cozinha.', emotion: 'nervous'),
      ],
    },
    status: 'open',
  );
}

void main() {
  test('info reports the native engine and the Boca in use', () async {
    final engine = NativeGameEngine(host: FakeHost(bocaOnDevice: true));
    final info = await engine.info();
    expect(info.native, isTrue);
    expect(info.bocaOnDevice, isTrue);
    expect(info.bocaName, 'Qwen2.5-0.5B-Instruct Q4_K_M');
  });

  test('case file maps suspects, transcript and status; clues stay empty', () async {
    final engine = NativeGameEngine(host: FakeHost());
    final file = await engine.startCase(CaseDifficulty.normal);
    expect(file.id, 'seed00003');
    expect(file.briefing.suspects.single.name, 'Lia');
    expect(file.clues, isEmpty);
    expect(file.status, CaseStatus.open);
    final line = file.transcripts['lia']!.last;
    expect(line.fromPlayer, isFalse);
    expect(line.emotion, Emotion.nervous);
    expect(file.transcripts['lia']!.first.emotion, isNull);
  });

  test('ask returns the suspect reply with its tone', () async {
    final host = FakeHost();
    final engine = NativeGameEngine(host: host);
    final turn = await engine.ask(caseId: 'seed00003', suspectId: 'lia', text: 'qualquer coisa');
    expect(host.lastAskSuspect, 'lia');
    expect(turn.line.text, 'Eu estava na cozinha.');
    expect(turn.line.emotion, Emotion.neutral);
    expect(turn.newClue, isNull);
  });

  test('accuse ignores clues and maps the verdict', () async {
    final host = FakeHost();
    final engine = NativeGameEngine(host: host);
    final verdict = await engine.accuse(caseId: 'seed00003', suspectId: 'lia', clueIds: const []);
    expect(verdict.correct, isFalse);
    expect(verdict.status, CaseStatus.wrongAccusation);
    final right = await engine.accuse(caseId: 'seed00003', suspectId: 'celia', clueIds: const []);
    expect(right.correct, isTrue);
    expect(right.status, CaseStatus.solved);
  });

  test('reveal maps the lies and reports no missed clues', () async {
    final engine = NativeGameEngine(host: FakeHost());
    final reveal = await engine.reveal('seed00003');
    expect(reveal.culpritId, 'celia');
    expect(reveal.lies.single.truth, 'Lia estava na biblioteca.');
    expect(reveal.missedClueIds, isEmpty);
  });

  test('features the native engine does not have throw GameEngineException', () async {
    final engine = NativeGameEngine(host: FakeHost());
    await expectLater(
      engine.testMicrophone(),
      throwsA(isA<GameEngineException>()),
    );
    await expectLater(
      engine.transcribeRecording(),
      throwsA(isA<GameEngineException>()),
    );
    await expectLater(
      engine.confront(caseId: 'seed00003', suspectId: 'lia', clueId: 'x'),
      throwsA(isA<GameEngineException>()),
    );
    await expectLater(
      engine.downloadModels().toList(),
      throwsA(isA<GameEngineException>()),
    );
  });

  test('channel errors become GameEngineException', () async {
    final engine = NativeGameEngine(
      host: FakeHost(failWith: PlatformException(code: 'error', message: 'case already closed')),
    );
    await expectLater(
      engine.ask(caseId: 'seed00003', suspectId: 'lia', text: 'x'),
      throwsA(
        isA<GameEngineException>().having((e) => e.message, 'message', 'case already closed'),
      ),
    );
  });

  test('selectEngine keeps the native engine when the host answers', () async {
    final native = NativeGameEngine(host: FakeHost());
    final fallback = ScriptedGameEngine(latency: Duration.zero);
    expect(await selectEngine(native: native, fallback: fallback), same(native));
  });

  test('selectEngine falls back to the scripted engine when no host is registered', () async {
    final native = NativeGameEngine(
      host: FakeHost(failWith: PlatformException(code: 'channel-error', message: 'no host')),
    );
    final fallback = ScriptedGameEngine(latency: Duration.zero);
    expect(await selectEngine(native: native, fallback: fallback), same(fallback));
  });

  test('scripted engine reports itself as not native', () async {
    final info = await ScriptedGameEngine(latency: Duration.zero).info();
    expect(info.native, isFalse);
    expect(info.bocaOnDevice, isFalse);
  });
}
