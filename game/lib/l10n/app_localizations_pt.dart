// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Portuguese (`pt`).
class AppLocalizationsPt extends AppLocalizations {
  AppLocalizationsPt([String locale = 'pt']) : super(locale);

  @override
  String get appTitle => 'Caso Aberto';

  @override
  String get commonNext => 'Continuar';

  @override
  String get commonBack => 'Voltar';

  @override
  String get commonRetry => 'Tentar de novo';

  @override
  String get commonCancel => 'Cancelar';

  @override
  String get commonLoading => 'Carregando…';

  @override
  String get commonErrorTitle => 'Algo deu errado';

  @override
  String get commonErrorBody =>
      'Não foi possível concluir. Verifique o motor e tente de novo.';

  @override
  String get onboardingWelcomeTitle => 'Bem-vindo, detetive';

  @override
  String get onboardingWelcomeBody =>
      'Você vai interrogar suspeitos por voz ou por texto e descobrir quem cometeu o crime. Tudo roda no seu celular, sem internet.';

  @override
  String get onboardingModelsTitle => 'Baixar os modelos';

  @override
  String onboardingModelsBody(Object sizeMb) {
    return 'Os modelos de voz e de conversa somam $sizeMb MB. O download acontece só uma vez.';
  }

  @override
  String get onboardingModelsStart => 'Baixar agora';

  @override
  String onboardingModelsProgress(Object percent) {
    return 'Baixando… $percent%';
  }

  @override
  String get onboardingModelsDone => 'Modelos prontos';

  @override
  String get onboardingMicTitle => 'Testar o microfone';

  @override
  String get onboardingMicBody =>
      'Fale uma frase curta. Se preferir, pule este passo e jogue só com texto.';

  @override
  String get onboardingMicTest => 'Testar microfone';

  @override
  String get onboardingMicOk => 'Microfone funcionando';

  @override
  String get onboardingMicFail =>
      'Não ouvi nada. Confira a permissão do microfone ou use o modo texto.';

  @override
  String get onboardingMicSkip => 'Usar só texto';

  @override
  String get onboardingProfileTitle => 'Perfil do aparelho';

  @override
  String get onboardingProfileBody =>
      'Escolha quanto o jogo pode usar do aparelho. O automático é o recomendado.';

  @override
  String get onboardingStart => 'Começar a jogar';

  @override
  String get profileAuto => 'Automático';

  @override
  String get profileAutoDesc =>
      'O jogo escolhe conforme a memória e a temperatura do aparelho.';

  @override
  String get profileLow => 'Economia';

  @override
  String get profileLowDesc => 'Respostas mais curtas e menos animações.';

  @override
  String get profileBalanced => 'Equilibrado';

  @override
  String get profileBalancedDesc => 'Boa qualidade com consumo moderado.';

  @override
  String get profileHigh => 'Máximo';

  @override
  String get profileHighDesc => 'Maior qualidade. Usa mais bateria.';

  @override
  String get homeTitle => 'Caso Aberto';

  @override
  String get homeNewCase => 'Novo caso';

  @override
  String get homeContinue => 'Continuar investigação';

  @override
  String get homeNoCurrent => 'Nenhum caso em andamento.';

  @override
  String get homeHistory => 'Histórico de casos';

  @override
  String get homeProfile => 'Perfil do detetive';

  @override
  String get homeSettings => 'Configurações';

  @override
  String get homeHistoryEmpty => 'Nenhum caso ainda';

  @override
  String get homeHistoryEmptyBody => 'Comece um novo caso e ele aparece aqui.';

  @override
  String get homeStatusOpen => 'Em andamento';

  @override
  String get homeStatusSolved => 'Resolvido';

  @override
  String get homeStatusWrong => 'Acusação errada';

  @override
  String get briefingTitle => 'Briefing do caso';

  @override
  String get briefingWhatTitle => 'O que aconteceu';

  @override
  String get briefingWhereTitle => 'Onde';

  @override
  String get briefingSuspectsTitle => 'Suspeitos';

  @override
  String get briefingOpenBoard => 'Abrir quadro de investigação';

  @override
  String get boardTitle => 'Quadro de investigação';

  @override
  String get boardTabSuspects => 'Suspeitos';

  @override
  String get boardTabClues => 'Pistas';

  @override
  String get boardTabTimeline => 'Linha do tempo';

  @override
  String get boardTabNotes => 'Anotações';

  @override
  String get boardCluesEmpty =>
      'Nenhuma pista ainda. Interrogue os suspeitos para descobrir.';

  @override
  String get boardTimelineEmpty =>
      'A linha do tempo se monta conforme você descobre fatos.';

  @override
  String get boardNotesLabel => 'Suas anotações';

  @override
  String get boardNotesHint => 'Hipóteses, horários, contradições…';

  @override
  String boardInterrogate(Object name) {
    return 'Interrogar $name';
  }

  @override
  String get boardAccuse => 'Fazer acusação';

  @override
  String boardCluesCount(num count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count pistas',
      one: '1 pista',
      zero: 'Nenhuma pista',
    );
    return '$_temp0';
  }

  @override
  String get boardErrorBody => 'Não foi possível carregar o caso.';

  @override
  String interrogateTitle(Object name) {
    return 'Interrogatório: $name';
  }

  @override
  String get interrogateListening => 'Ouvindo você';

  @override
  String get interrogateSpeaking => 'Respondendo';

  @override
  String get interrogateThinking => 'Pensando…';

  @override
  String get interrogateIdle => 'Pronto para ouvir';

  @override
  String get interrogateMicStart => 'Falar';

  @override
  String get interrogateMicStop => 'Parar e enviar';

  @override
  String get interrogateMicHint =>
      'Toque para falar e toque de novo para enviar.';

  @override
  String get interrogateTextHint => 'Digite sua pergunta';

  @override
  String get interrogateSend => 'Enviar';

  @override
  String get interrogateShowClue => 'Mostrar pista';

  @override
  String get interrogateConfront => 'Confrontar com pista';

  @override
  String get interrogateCluePickTitle => 'Qual pista mostrar?';

  @override
  String get interrogateNoCluesToShow =>
      'Você ainda não tem pistas para mostrar.';

  @override
  String get interrogateCaptions => 'Legendas';

  @override
  String get interrogateTextMode => 'Modo texto';

  @override
  String get interrogateTranscriptEmpty =>
      'Comece perguntando algo ao suspeito.';

  @override
  String get interrogateYou => 'Você';

  @override
  String interrogateNewClue(Object title) {
    return 'Nova pista: $title';
  }

  @override
  String get interrogateSendError => 'Não consegui a resposta. Tente de novo.';

  @override
  String get interrogateMicError =>
      'Não consegui ouvir. Tente de novo ou use o texto.';

  @override
  String interrogateToneLabel(Object label) {
    return 'Tom aparente: $label';
  }

  @override
  String get emotionNeutral => 'neutro';

  @override
  String get emotionNervous => 'inquieto';

  @override
  String get emotionAngry => 'irritado';

  @override
  String get emotionCalm => 'calmo';

  @override
  String get emotionSad => 'abatido';

  @override
  String get emotionAmused => 'divertido';

  @override
  String get accuseTitle => 'Acusação';

  @override
  String get accuseChooseSuspect => 'Quem é o culpado?';

  @override
  String get accuseChooseClues => 'Quais pistas provam isso?';

  @override
  String get accuseNoClues => 'Você ainda não tem pistas.';

  @override
  String accuseSelectedCount(num count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count pistas selecionadas',
      one: '1 pista selecionada',
      zero: 'Nenhuma pista selecionada',
    );
    return '$_temp0';
  }

  @override
  String get accuseWarning =>
      'Uma acusação errada encerra o caso. Confira as pistas antes de confirmar.';

  @override
  String get accuseConfirm => 'Confirmar acusação';

  @override
  String get revealTitle => 'Revelação';

  @override
  String get revealCorrect => 'Você acertou';

  @override
  String get revealWrong => 'Não foi dessa vez';

  @override
  String get revealSolution => 'A solução';

  @override
  String get revealChain => 'A cadeia de dedução';

  @override
  String get revealLies => 'Todas as mentiras';

  @override
  String revealLiesFor(Object name) {
    return '$name disse:';
  }

  @override
  String revealTruth(Object truth) {
    return 'A verdade: $truth';
  }

  @override
  String get revealNoLies => 'Ninguém mentiu sobre isso.';

  @override
  String get revealMissed => 'Pistas que você deixou passar';

  @override
  String get revealNoneMissed =>
      'Você não deixou passar nenhuma pista essencial.';

  @override
  String get revealPlayAgain => 'Jogar outro caso';

  @override
  String get revealBackHome => 'Voltar ao início';

  @override
  String get profileTitle => 'Perfil do detetive';

  @override
  String get profileCasesPlayed => 'Casos jogados';

  @override
  String get profileSolved => 'Casos resolvidos';

  @override
  String get profileAccuracy => 'Acertos nas acusações';

  @override
  String get profileAdaptationTitle =>
      'Como os suspeitos estão se adaptando a você';

  @override
  String profileAdaptationBody(Object summary) {
    return '$summary';
  }

  @override
  String get profileEmpty =>
      'Jogue seu primeiro caso para ver suas estatísticas.';

  @override
  String get profileErrorBody => 'Não foi possível carregar seu perfil.';

  @override
  String get settingsTitle => 'Configurações';

  @override
  String get settingsSectionPlay => 'Jogo';

  @override
  String get settingsVoiceMode => 'Modo voz';

  @override
  String get settingsVoiceModeBody => 'Desligado, o jogo usa só texto.';

  @override
  String get settingsCaptions => 'Legendas sempre visíveis';

  @override
  String get settingsFontSize => 'Tamanho da fonte';

  @override
  String get settingsFontSample =>
      'Assim o texto do interrogatório aparece na tela.';

  @override
  String get settingsDifficulty => 'Dificuldade';

  @override
  String get difficultyEasy => 'Fácil';

  @override
  String get difficultyNormal => 'Normal';

  @override
  String get difficultyHard => 'Difícil';

  @override
  String get settingsSectionLanguage => 'Idioma';

  @override
  String get settingsLanguage => 'Idioma do aplicativo';

  @override
  String get settingsLanguageNote => 'Os casos ainda são gerados em português.';

  @override
  String get settingsSectionDevice => 'Aparelho';

  @override
  String get settingsPerformance => 'Perfil de desempenho';

  @override
  String get settingsSectionPrivacy => 'Privacidade';

  @override
  String get settingsTelemetry => 'Enviar métricas de desempenho';

  @override
  String get settingsTelemetryBody =>
      'Opcional. Só números de desempenho, nunca áudio ou texto das conversas.';

  @override
  String get settingsDeleteLearning => 'Apagar dados de aprendizado';

  @override
  String get settingsDeleteConfirm =>
      'Apagar tudo o que os suspeitos aprenderam sobre você? Não dá para desfazer.';

  @override
  String get settingsDeleted => 'Dados de aprendizado apagados';

  @override
  String get modelEar => 'Ouvido (fala)';

  @override
  String get modelMind => 'Mente (decisões)';

  @override
  String get modelMouth => 'Boca (falas)';

  @override
  String get modelVoice => 'Voz (síntese)';

  @override
  String get interrogateAudioReply => 'Resposta em áudio. Toque para ler.';

  @override
  String get profileAdaptationEmpty =>
      'Dados insuficientes para descrever a adaptação ainda.';

  @override
  String get settingsEngine => 'Motor';

  @override
  String get homeEngineScripted =>
      'Demonstração: roteiro fixo, sem motor do aparelho.';

  @override
  String get homeEngineControl =>
      'Motor do aparelho, sem modelo de linguagem: falas de controle.';

  @override
  String homeEngineModel(Object boca) {
    return 'Motor do aparelho. Boca: $boca.';
  }
}
