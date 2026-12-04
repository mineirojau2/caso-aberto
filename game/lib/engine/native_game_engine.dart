import 'package:flutter/services.dart';

import 'game_engine.dart';
import 'native/engine_api.g.dart';

/// The real engine on Android, through the Pigeon channel (see pigeons/engine_api.dart).
///
/// The host (android/app .../NativeGameHost.kt) runs dialogue-core: the case document, the
/// rule-based Mente and the Boca (llama.cpp when its model file is on the phone, the template
/// control replies otherwise). Methods the engine does not have yet throw [GameEngineException]
/// so the screens show their error states instead of fake results.
class NativeGameEngine implements GameEngine {
  NativeGameEngine({GameHostApi? host}) : _host = host ?? GameHostApi();

  final GameHostApi _host;

  static const String unsupportedMessage = 'Not available in the native engine yet';

  @override
  Future<EngineInfo> info() async {
    final msg = await _call(_host.engineInfo);
    return EngineInfo(
      native: true,
      bocaOnDevice: msg.bocaOnDevice,
      bocaName: msg.bocaName,
    );
  }

  @override
  Future<List<ModelInfo>> modelStatus() async {
    final models = await _call(_host.modelStatus);
    return [
      for (final m in models)
        ModelInfo(id: m.id, sizeMb: m.sizeMb, installed: m.installed),
    ];
  }

  @override
  Stream<double> downloadModels() =>
      Stream.error(const GameEngineException(unsupportedMessage));

  @override
  Future<bool> testMicrophone() =>
      Future.error(const GameEngineException(unsupportedMessage));

  @override
  Future<List<CaseSummary>> listCases() async {
    final cases = await _call(_host.listCases);
    return [for (final c in cases) _summary(c)];
  }

  @override
  Future<CaseSummary?> currentCase() async {
    final c = await _call(_host.currentCase);
    return c == null ? null : _summary(c);
  }

  @override
  Future<CaseFile> startCase(CaseDifficulty difficulty) async {
    final msg = await _call(() => _host.startCase(difficulty.name));
    return _file(msg);
  }

  @override
  Future<CaseFile> loadCase(String caseId) async {
    final msg = await _call(() => _host.loadCase(caseId));
    return _file(msg);
  }

  @override
  Future<SuspectTurn> ask({
    required String caseId,
    required String suspectId,
    required String text,
  }) async {
    // The host plays the case's scripted question for this suspect; [text] is not used yet.
    final line = await _call(() => _host.ask(caseId, suspectId, text));
    return SuspectTurn(line: _line(line));
  }

  @override
  Future<String> transcribeRecording() =>
      Future.error(const GameEngineException(unsupportedMessage));

  @override
  Future<SuspectTurn> confront({
    required String caseId,
    required String suspectId,
    required String clueId,
  }) => Future.error(const GameEngineException(unsupportedMessage));

  @override
  Future<Verdict> accuse({
    required String caseId,
    required String suspectId,
    required List<String> clueIds,
  }) async {
    // The native case has no clues yet, so the verdict depends on the suspect only.
    final v = await _call(() => _host.accuse(caseId, suspectId));
    return Verdict(correct: v.correct, status: _status(v.status));
  }

  @override
  Future<CaseReveal> reveal(String caseId) async {
    final r = await _call(() => _host.reveal(caseId));
    return CaseReveal(
      culpritId: r.culpritId,
      solution: r.solution,
      deductionChain: r.deductionChain,
      lies: [
        for (final lie in r.lies)
          Lie(suspectId: lie.suspectId, said: lie.said, truth: lie.truth),
      ],
      missedClueIds: const [],
    );
  }

  @override
  Future<DetectiveProfile> profile() async {
    final p = await _call(_host.profile);
    return DetectiveProfile(
      casesPlayed: p.casesPlayed,
      casesSolved: p.casesSolved,
      accusations: p.accusations,
      correctAccusations: p.correctAccusations,
      adaptationSummary: p.adaptationSummary,
    );
  }

  @override
  Future<void> deleteLearningData() => _call(_host.deleteLearningData);

  /// Runs one host call and turns channel failures into [GameEngineException].
  Future<T> _call<T>(Future<T> Function() call) async {
    try {
      return await call();
    } on PlatformException catch (error) {
      throw GameEngineException(error.message ?? error.code);
    } on MissingPluginException {
      throw const GameEngineException('native engine not registered');
    }
  }

  CaseSummary _summary(CaseSummaryMsg c) =>
      CaseSummary(id: c.id, title: c.title, status: _status(c.status));

  CaseFile _file(CaseMsg c) {
    return CaseFile(
      id: c.id,
      briefing: CaseBriefing(
        title: c.title,
        what: c.what,
        where: c.where,
        suspects: [
          for (final s in c.suspects)
            Suspect(id: s.id, name: s.name, role: s.role, description: s.description),
        ],
      ),
      clues: const [],
      foundClueIds: const [],
      timeline: const [],
      transcripts: {
        for (final entry in c.transcripts.entries)
          entry.key: [for (final line in entry.value) _line(line)],
      },
      status: _status(c.status),
    );
  }

  TranscriptLine _line(TranscriptLineMsg line) => TranscriptLine(
    fromPlayer: line.fromPlayer,
    text: line.text,
    emotion: _emotion(line.emotion),
  );

  static Emotion? _emotion(String? label) {
    for (final e in Emotion.values) {
      if (e.name == label) return e;
    }
    return null;
  }

  static CaseStatus _status(String label) {
    for (final s in CaseStatus.values) {
      if (s.name == label) return s;
    }
    throw GameEngineException('unknown case status: $label');
  }
}
