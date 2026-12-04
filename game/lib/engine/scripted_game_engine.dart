import 'game_engine.dart';

/// Stand-in for the real engine. It runs one fixed, fair case from a script.
///
/// Replies come from keyword rules, so the screens can be played end to end
/// without models, a microphone or a device. Nothing here is a measurement:
/// latency, model sizes and profiles are placeholders until the real engine
/// reports real values.
class ScriptedGameEngine implements GameEngine {
  ScriptedGameEngine({
    this.latency = const Duration(milliseconds: 400),
    this.failOnStart = false,
    this.failOnLoad = false,
    this.failOnAsk = false,
    this.micHears = true,
  });

  /// Simulated engine latency. Tests use [Duration.zero].
  final Duration latency;
  final bool failOnStart;
  final bool failOnLoad;
  final bool failOnAsk;
  final bool micHears;

  final Map<String, _CaseState> _cases = {};
  final List<String> _order = [];
  String? _currentId;
  int _questionsAsked = 0;
  int _recordingIndex = 0;

  final List<ModelInfo> _models = [
    const ModelInfo(id: 'ouvido', sizeMb: 75, installed: false),
    const ModelInfo(id: 'mente', sizeMb: 40, installed: false),
    const ModelInfo(id: 'boca', sizeMb: 180, installed: false),
    const ModelInfo(id: 'voz', sizeMb: 60, installed: false),
  ];

  Future<T> _simulate<T>(T Function() body) async {
    await Future<void>.delayed(latency);
    return body();
  }

  _CaseState _state(String caseId) {
    final state = _cases[caseId];
    if (state == null) {
      throw const GameEngineException('case not found');
    }
    return state;
  }

  CaseFile _file(_CaseState s) {
    return CaseFile(
      id: s.id,
      briefing: _briefing,
      clues: _clues,
      foundClueIds: List.unmodifiable(s.found),
      timeline: List.unmodifiable(s.timeline),
      transcripts: {
        for (final e in s.transcripts.entries)
          e.key: List.unmodifiable(e.value),
      },
      status: s.status,
    );
  }

  @override
  Future<EngineInfo> info() => _simulate(
    () => const EngineInfo(
      native: false,
      bocaOnDevice: false,
      bocaName: 'roteiro fixo (sem motor)',
    ),
  );

  @override
  Future<List<ModelInfo>> modelStatus() =>
      _simulate(() => List.unmodifiable(_models));

  @override
  Stream<double> downloadModels() async* {
    const steps = 4;
    for (var i = 1; i <= steps; i++) {
      await Future<void>.delayed(latency);
      yield i / steps;
    }
    for (var i = 0; i < _models.length; i++) {
      final m = _models[i];
      _models[i] = ModelInfo(id: m.id, sizeMb: m.sizeMb, installed: true);
    }
  }

  @override
  Future<bool> testMicrophone() => _simulate(() => micHears);

  @override
  Future<List<CaseSummary>> listCases() => _simulate(() {
    return [
      for (final id in _order.reversed)
        CaseSummary(id: id, title: _briefing.title, status: _cases[id]!.status),
    ];
  });

  @override
  Future<CaseSummary?> currentCase() => _simulate(() {
    final id = _currentId;
    if (id == null) return null;
    final s = _cases[id]!;
    if (s.status != CaseStatus.open) return null;
    return CaseSummary(id: id, title: _briefing.title, status: s.status);
  });

  @override
  Future<CaseFile> startCase(CaseDifficulty difficulty) async {
    await Future<void>.delayed(latency);
    if (failOnStart) {
      throw const GameEngineException('could not start case');
    }
    final id = 'caso-${_order.length + 1}';
    final state = _CaseState(id: id, difficulty: difficulty);
    _cases[id] = state;
    _order.add(id);
    _currentId = id;
    return _file(state);
  }

  @override
  Future<CaseFile> loadCase(String caseId) => _simulate(() {
    if (failOnLoad) {
      throw const GameEngineException('could not load case');
    }
    return _file(_state(caseId));
  });

  @override
  Future<SuspectTurn> ask({
    required String caseId,
    required String suspectId,
    required String text,
  }) async {
    await Future<void>.delayed(latency);
    if (failOnAsk) {
      throw const GameEngineException('could not get reply');
    }
    final s = _state(caseId);
    _requireOpen(s);
    _questionsAsked++;
    final rule = _matchRule(_askRules[suspectId]!, text);
    return _speak(s, suspectId, text, rule);
  }

  @override
  Future<String> transcribeRecording() => _simulate(() {
    final phrase = _recordings[_recordingIndex % _recordings.length];
    _recordingIndex++;
    return phrase;
  });

  @override
  Future<SuspectTurn> confront({
    required String caseId,
    required String suspectId,
    required String clueId,
  }) async {
    await Future<void>.delayed(latency);
    final s = _state(caseId);
    _requireOpen(s);
    if (!s.found.contains(clueId)) {
      throw const GameEngineException('clue not found');
    }
    final rule =
        _confrontRules['$suspectId|$clueId'] ??
        const _Rule(
          keys: [],
          reply: 'Não sei nada sobre isso.',
          emotion: Emotion.neutral,
        );
    final clue = _clues.firstWhere((c) => c.id == clueId);
    return _speak(s, suspectId, 'Mostrei: ${clue.title}', rule);
  }

  @override
  Future<Verdict> accuse({
    required String caseId,
    required String suspectId,
    required List<String> clueIds,
  }) => _simulate(() {
    final s = _state(caseId);
    _requireOpen(s);
    final selectedOk = _requiredClueIds.every(clueIds.contains);
    final correct = suspectId == _culpritId && selectedOk;
    s.status = correct ? CaseStatus.solved : CaseStatus.wrongAccusation;
    s.accused = true;
    return Verdict(correct: correct, status: s.status);
  });

  @override
  Future<CaseReveal> reveal(String caseId) => _simulate(() {
    final s = _state(caseId);
    if (!s.accused) {
      throw const GameEngineException('reveal before accusation');
    }
    return CaseReveal(
      culpritId: _culpritId,
      solution: _solution,
      deductionChain: _deductionChain,
      lies: List.unmodifiable(s.lies),
      missedClueIds: [
        for (final id in _requiredClueIds)
          if (!s.found.contains(id)) id,
      ],
    );
  });

  @override
  Future<DetectiveProfile> profile() => _simulate(() {
    final solved = _cases.values
        .where((c) => c.status == CaseStatus.solved)
        .length;
    final accused = _cases.values.where((c) => c.accused).length;
    return DetectiveProfile(
      casesPlayed: _cases.length,
      casesSolved: solved,
      accusations: accused,
      correctAccusations: solved,
      adaptationSummary: _questionsAsked >= 6
          ? 'Eles já percebem que você checa horários antes de perguntar sobre pessoas.'
          : null,
    );
  });

  @override
  Future<void> deleteLearningData() => _simulate(() {
    _questionsAsked = 0;
  });

  void _requireOpen(_CaseState s) {
    if (s.status != CaseStatus.open) {
      throw const GameEngineException('case already closed');
    }
  }

  SuspectTurn _speak(
    _CaseState s,
    String suspectId,
    String playerText,
    _Rule rule,
  ) {
    s.transcripts[suspectId]!.add(
      TranscriptLine(fromPlayer: true, text: playerText),
    );
    final line = TranscriptLine(
      fromPlayer: false,
      text: rule.reply,
      emotion: rule.emotion,
    );
    s.transcripts[suspectId]!.add(line);

    if (rule.isLie) {
      s.lies.add(
        Lie(suspectId: suspectId, said: rule.reply, truth: rule.truth!),
      );
    }

    Clue? unlocked;
    final clueId = rule.clueId;
    if (clueId != null && s.found.add(clueId)) {
      unlocked = _clues.firstWhere((c) => c.id == clueId);
      s.timeline.add(_timelineFor[clueId]!);
    }
    return SuspectTurn(line: line, newClue: unlocked);
  }

  _Rule _matchRule(List<_Rule> rules, String text) {
    final folded = _fold(text);
    for (final rule in rules) {
      if (rule.keys.any(folded.contains)) return rule;
    }
    return rules.last;
  }

  static String _fold(String input) {
    const from = 'áàâãéêíóôõúüç';
    const to = 'aaaaeeiooouuc';
    var out = input.toLowerCase();
    for (var i = 0; i < from.length; i++) {
      out = out.replaceAll(from[i], to[i]);
    }
    return out;
  }
}

class _CaseState {
  _CaseState({required this.id, required this.difficulty});

  final String id;
  final CaseDifficulty difficulty;
  final Set<String> found = {};
  final List<String> timeline = [];
  final Map<String, List<TranscriptLine>> transcripts = {
    for (final s in _suspects) s.id: <TranscriptLine>[],
  };
  final List<Lie> lies = [];
  CaseStatus status = CaseStatus.open;
  bool accused = false;
}

class _Rule {
  const _Rule({
    required this.keys,
    required this.reply,
    required this.emotion,
    this.isLie = false,
    this.truth,
    this.clueId,
  });

  /// Folded keywords (lowercase, no accents). The last rule of a list is the fallback.
  final List<String> keys;
  final String reply;
  final Emotion emotion;
  final bool isLie;
  final String? truth;
  final String? clueId;
}

const _suspects = [
  Suspect(
    id: 'helena',
    name: 'Helena Duarte',
    role: 'Curadora',
    description: 'Organizou a exposição. Fala pouco e com precisão. Circulou pelo salão durante a inauguração.',
  ),
  Suspect(
    id: 'renato',
    name: 'Renato Lima',
    role: 'Chefe de segurança',
    description: 'Cuida das rondas e do painel de alarmes. Calça 42, segundo o uniforme da equipe.',
  ),
  Suspect(
    id: 'marta',
    name: 'Marta Ribeiro',
    role: 'Restauradora',
    description: 'Cuidou da moldura da Lua de Prata. Parece sempre preocupada com dinheiro.',
  ),
];

const _briefing = CaseBriefing(
  title: 'A Lua de Prata',
  what: 'Durante a inauguração da exposição, o quadro "A Lua de Prata" sumiu da sala leste entre 23h e meia-noite. O alarme do corredor leste ficou desligado por cerca de vinte minutos.',
  where: 'Galeria Aurora, sala leste, segundo andar',
  suspects: _suspects,
);

const _clues = [
  Clue(
    id: 'alarme',
    title: 'Registro do alarme',
    description: 'O painel mostra o alarme do corredor leste desligado às 23h12, com código da equipe de segurança.',
  ),
  Clue(
    id: 'chave',
    title: 'Chave reserva fora do lugar',
    description: 'A chave reserva do depósito não estava no armário às 23h.',
  ),
  Clue(
    id: 'taxi',
    title: 'Recibo de táxi',
    description: 'Recibo de táxi para o bairro do Porto, emitido às 23h40, em nome de R. Lima.',
  ),
  Clue(
    id: 'pegada',
    title: 'Pegada no piso',
    description:
        'Pegada de sapato número 42 no piso encerado, perto da sala leste.',
  ),
  Clue(
    id: 'extrato',
    title: 'Extrato bancário',
    description: 'Mostra dívidas recentes de Marta Ribeiro. Não tem ligação com o roubo.',
  ),
];

const _timelineFor = {
  'alarme': '23h12: alarme do corredor leste desligado com código da equipe',
  'chave': '23h: chave reserva do depósito fora do armário',
  'taxi': '23h40: táxi para o bairro do Porto, em nome de R. Lima',
  'pegada': 'Antes da meia-noite: pegada de número 42 na sala leste',
  'extrato': 'Dívidas recentes de Marta Ribeiro (sem ligação com o roubo)',
};

const _culpritId = 'renato';
const _requiredClueIds = ['alarme', 'taxi', 'pegada'];

const _solution =
    'Renato Lima desligou o alarme com o código da equipe, pegou a Lua de Prata e saiu para o bairro do Porto.';

const _deductionChain = [
  'O alarme foi desligado às 23h12 com o código da equipe de segurança.',
  'Só a equipe tinha acesso ao painel, e Renato era o responsável pelas rondas.',
  'A pegada de número 42 bate com o calçado de Renato, que calça 42.',
  'O táxi das 23h40 mostra que Renato saiu do prédio enquanto dizia estar na portaria.',
];

const _recordings = [
  'Onde você estava na hora em que o alarme foi desligado?',
  'Você viu alguém perto da sala leste depois das onze?',
  'Quem tinha acesso à chave reserva do depósito?',
];

/// Keyword rules for free questions. The last rule of each list is the fallback.
const _askRules = <String, List<_Rule>>{
  'helena': [
    _Rule(
      keys: ['alarme', 'portaria', 'corredor'],
      reply: 'Eu não cuido da portaria. Pergunte à segurança.',
      emotion: Emotion.calm,
    ),
    _Rule(
      keys: ['onde', 'estava', 'noite'],
      reply:
          'Estava no escritório a noite toda, revisando a lista de convidados.',
      emotion: Emotion.calm,
      isLie: true,
      truth: 'Estava no depósito conversando com a equipe da limpeza, e não viu o corredor leste.',
    ),
    _Rule(
      keys: ['quadro', 'lua', 'prata'],
      reply: 'Vi a Lua de Prata às 22h, pendurada na parede. Estava perfeita.',
      emotion: Emotion.neutral,
    ),
    _Rule(
      keys: ['chave', 'deposito'],
      reply: 'O depósito é da equipe. Eu não tenho acesso a ele.',
      emotion: Emotion.neutral,
    ),
    _Rule(
      keys: [],
      reply:
          'Já falei tudo o que sabia. Se precisar de mais, pergunte à equipe.',
      emotion: Emotion.neutral,
    ),
  ],
  'renato': [
    _Rule(
      keys: ['alarme', 'corredor', 'ronda'],
      reply: 'Fiz a ronda às 23h e o alarme estava normal. Se o painel marcou outra coisa, o erro é dele.',
      emotion: Emotion.angry,
      isLie: true,
      truth: 'Desligou o alarme do corredor leste às 23h12 com o código da equipe.',
      clueId: 'alarme',
    ),
    _Rule(
      keys: ['onde', 'estava', 'noite'],
      reply: 'Fiquei na portaria o tempo todo, como sempre.',
      emotion: Emotion.nervous,
      isLie: true,
      truth:
          'Saiu do prédio para o bairro do Porto por cerca de vinte minutos.',
    ),
    _Rule(
      keys: ['chave', 'deposito'],
      reply: 'A chave reserva fica com a diretoria. Eu não mexo nela.',
      emotion: Emotion.nervous,
      isLie: true,
      truth: 'Pegou a chave reserva do armário para entrar no depósito.',
      clueId: 'chave',
    ),
    _Rule(
      keys: ['taxi', 'porto', 'recibo'],
      reply: 'Que táxi? Não peguei táxi nenhum esta noite.',
      emotion: Emotion.nervous,
      isLie: true,
      truth: 'Pegou um táxi para o bairro do Porto às 23h40.',
    ),
    _Rule(
      keys: ['pegada', 'sapato', 'piso', 'bota'],
      reply:
          'Sapato? Eu uso botas da segurança. Esse piso fica sujo toda noite.',
      emotion: Emotion.nervous,
      isLie: true,
      truth: 'A pegada de número 42 era dele.',
    ),
    _Rule(
      keys: [],
      reply: 'Já falei tudo o que sabia. Está tudo no relatório.',
      emotion: Emotion.neutral,
    ),
  ],
  'marta': [
    _Rule(
      keys: ['divida', 'dinheiro', 'financ'],
      reply: 'Tenho problemas financeiros, sim. Mas não roubaria arte.',
      emotion: Emotion.sad,
    ),
    _Rule(
      keys: ['noite', 'onde', 'estava', 'corredor', 'leste'],
      reply: 'Estava no ateliê, restaurando a moldura. Passei pelo corredor leste antes da meia-noite e vi uma pegada no piso.',
      emotion: Emotion.neutral,
      clueId: 'pegada',
    ),
    _Rule(
      keys: ['quadro', 'lua', 'prata'],
      reply: 'Trabalhei nele por semanas. Sei exatamente quanto ele vale.',
      emotion: Emotion.neutral,
    ),
    _Rule(
      keys: ['renato', 'seguranca'],
      reply: 'O Renato saiu do prédio num táxi depois das onze. Eu vi da janela do ateliê.',
      emotion: Emotion.neutral,
      clueId: 'taxi',
    ),
    _Rule(
      keys: [],
      reply: 'Não sei o que mais dizer.',
      emotion: Emotion.neutral,
    ),
  ],
};

/// Replies when the player shows a clue. Missing pairs use a default reply.
const _confrontRules = <String, _Rule>{
  'renato|alarme': _Rule(
    keys: [],
    reply: 'O painel deve estar com defeito. Eu fiz a ronda.',
    emotion: Emotion.angry,
    isLie: true,
    truth: 'Desligou o alarme do corredor leste às 23h12.',
  ),
  'renato|taxi': _Rule(
    keys: [],
    reply: 'Tudo bem, saí por vinte minutos para encontrar alguém. Mas não toquei no quadro.',
    emotion: Emotion.sad,
  ),
  'renato|pegada': _Rule(
    keys: [],
    reply: 'Pode ser. Mas um sapato não prova nada.',
    emotion: Emotion.nervous,
  ),
  'renato|chave': _Rule(
    keys: [],
    reply: 'Ninguém pegou a chave. Ela só estava guardada em outro lugar.',
    emotion: Emotion.nervous,
    isLie: true,
    truth: 'Pegou a chave reserva do armário para entrar no depósito.',
  ),
  'helena|pegada': _Rule(
    keys: [],
    reply: 'Meu pé é número 37. Não sou eu.',
    emotion: Emotion.calm,
  ),
  'helena|alarme': _Rule(
    keys: [],
    reply: 'Não tenho código de alarme. Pergunte à equipe.',
    emotion: Emotion.neutral,
  ),
  'marta|extrato': _Rule(
    keys: [],
    reply: 'Devo, sim, mas o pagamento já está combinado.',
    emotion: Emotion.sad,
  ),
};
