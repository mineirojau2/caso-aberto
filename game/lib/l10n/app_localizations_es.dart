// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Spanish Castilian (`es`).
class AppLocalizationsEs extends AppLocalizations {
  AppLocalizationsEs([String locale = 'es']) : super(locale);

  @override
  String get appTitle => 'Caso Abierto';

  @override
  String get commonNext => 'Continuar';

  @override
  String get commonBack => 'Volver';

  @override
  String get commonRetry => 'Intentar de nuevo';

  @override
  String get commonCancel => 'Cancelar';

  @override
  String get commonLoading => 'Cargando…';

  @override
  String get commonErrorTitle => 'Algo salió mal';

  @override
  String get commonErrorBody =>
      'No se pudo completar. Revisa el motor e inténtalo de nuevo.';

  @override
  String get onboardingWelcomeTitle => 'Bienvenido, detective';

  @override
  String get onboardingWelcomeBody =>
      'Interrogarás a sospechosos por voz o por texto para descubrir quién cometió el crimen. Todo funciona en tu celular, sin internet.';

  @override
  String get onboardingModelsTitle => 'Descargar los modelos';

  @override
  String onboardingModelsBody(Object sizeMb) {
    return 'Los modelos de voz y de conversación suman $sizeMb MB. La descarga se hace una sola vez.';
  }

  @override
  String get onboardingModelsStart => 'Descargar ahora';

  @override
  String onboardingModelsProgress(Object percent) {
    return 'Descargando… $percent%';
  }

  @override
  String get onboardingModelsDone => 'Modelos listos';

  @override
  String get onboardingMicTitle => 'Probar el micrófono';

  @override
  String get onboardingMicBody =>
      'Di una frase corta. Si lo prefieres, omite este paso y juega solo con texto.';

  @override
  String get onboardingMicTest => 'Probar micrófono';

  @override
  String get onboardingMicOk => 'El micrófono funciona';

  @override
  String get onboardingMicFail =>
      'No escuché nada. Revisa el permiso del micrófono o usa el modo texto.';

  @override
  String get onboardingMicSkip => 'Usar solo texto';

  @override
  String get onboardingProfileTitle => 'Perfil del dispositivo';

  @override
  String get onboardingProfileBody =>
      'Elige cuánto puede usar el juego del dispositivo. El automático es el recomendado.';

  @override
  String get onboardingStart => 'Empezar a jugar';

  @override
  String get profileAuto => 'Automático';

  @override
  String get profileAutoDesc =>
      'El juego elige según la memoria y la temperatura del dispositivo.';

  @override
  String get profileLow => 'Ahorro';

  @override
  String get profileLowDesc => 'Respuestas más cortas y menos animaciones.';

  @override
  String get profileBalanced => 'Equilibrado';

  @override
  String get profileBalancedDesc => 'Buena calidad con consumo moderado.';

  @override
  String get profileHigh => 'Máximo';

  @override
  String get profileHighDesc => 'Mayor calidad. Gasta más batería.';

  @override
  String get homeTitle => 'Caso Abierto';

  @override
  String get homeNewCase => 'Caso nuevo';

  @override
  String get homeContinue => 'Continuar investigación';

  @override
  String get homeNoCurrent => 'No hay ningún caso en curso.';

  @override
  String get homeHistory => 'Historial de casos';

  @override
  String get homeProfile => 'Perfil del detective';

  @override
  String get homeSettings => 'Configuración';

  @override
  String get homeHistoryEmpty => 'Aún no hay casos';

  @override
  String get homeHistoryEmptyBody => 'Empieza un caso nuevo y aparecerá aquí.';

  @override
  String get homeStatusOpen => 'En curso';

  @override
  String get homeStatusSolved => 'Resuelto';

  @override
  String get homeStatusWrong => 'Acusación errónea';

  @override
  String get briefingTitle => 'Resumen del caso';

  @override
  String get briefingWhatTitle => 'Qué pasó';

  @override
  String get briefingWhereTitle => 'Dónde';

  @override
  String get briefingSuspectsTitle => 'Sospechosos';

  @override
  String get briefingOpenBoard => 'Abrir tablero de investigación';

  @override
  String get boardTitle => 'Tablero de investigación';

  @override
  String get boardTabSuspects => 'Sospechosos';

  @override
  String get boardTabClues => 'Pistas';

  @override
  String get boardTabTimeline => 'Cronología';

  @override
  String get boardTabNotes => 'Notas';

  @override
  String get boardCluesEmpty =>
      'Aún no hay pistas. Interroga a los sospechosos para encontrarlas.';

  @override
  String get boardTimelineEmpty =>
      'La cronología se completa a medida que descubres hechos.';

  @override
  String get boardNotesLabel => 'Tus notas';

  @override
  String get boardNotesHint => 'Hipótesis, horarios, contradicciones…';

  @override
  String boardInterrogate(Object name) {
    return 'Interrogar a $name';
  }

  @override
  String get boardAccuse => 'Hacer una acusación';

  @override
  String boardCluesCount(num count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count pistas',
      one: '1 pista',
      zero: 'Ninguna pista',
    );
    return '$_temp0';
  }

  @override
  String get boardErrorBody => 'No se pudo cargar el caso.';

  @override
  String interrogateTitle(Object name) {
    return 'Interrogatorio: $name';
  }

  @override
  String get interrogateListening => 'Escuchándote';

  @override
  String get interrogateSpeaking => 'Respondiendo';

  @override
  String get interrogateThinking => 'Pensando…';

  @override
  String get interrogateIdle => 'Listo para escuchar';

  @override
  String get interrogateMicStart => 'Hablar';

  @override
  String get interrogateMicStop => 'Parar y enviar';

  @override
  String get interrogateMicHint =>
      'Toca para hablar y toca de nuevo para enviar.';

  @override
  String get interrogateTextHint => 'Escribe tu pregunta';

  @override
  String get interrogateSend => 'Enviar';

  @override
  String get interrogateShowClue => 'Mostrar pista';

  @override
  String get interrogateConfront => 'Confrontar con pista';

  @override
  String get interrogateCluePickTitle => '¿Qué pista mostrar?';

  @override
  String get interrogateNoCluesToShow => 'Aún no tienes pistas para mostrar.';

  @override
  String get interrogateCaptions => 'Subtítulos';

  @override
  String get interrogateTextMode => 'Modo texto';

  @override
  String get interrogateTranscriptEmpty =>
      'Empieza preguntando algo al sospechoso.';

  @override
  String get interrogateYou => 'Tú';

  @override
  String interrogateNewClue(Object title) {
    return 'Nueva pista: $title';
  }

  @override
  String get interrogateSendError =>
      'No pude obtener la respuesta. Inténtalo de nuevo.';

  @override
  String get interrogateMicError =>
      'No pude escucharte. Inténtalo de nuevo o usa el texto.';

  @override
  String interrogateToneLabel(Object label) {
    return 'Tono aparente: $label';
  }

  @override
  String get emotionNeutral => 'neutral';

  @override
  String get emotionNervous => 'inquieto';

  @override
  String get emotionAngry => 'irritado';

  @override
  String get emotionCalm => 'tranquilo';

  @override
  String get emotionSad => 'abatido';

  @override
  String get emotionAmused => 'divertido';

  @override
  String get accuseTitle => 'Acusación';

  @override
  String get accuseChooseSuspect => '¿Quién es el culpable?';

  @override
  String get accuseChooseClues => '¿Qué pistas lo prueban?';

  @override
  String get accuseNoClues => 'Aún no tienes pistas.';

  @override
  String accuseSelectedCount(num count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count pistas seleccionadas',
      one: '1 pista seleccionada',
      zero: 'Ninguna pista seleccionada',
    );
    return '$_temp0';
  }

  @override
  String get accuseWarning =>
      'Una acusación errónea termina el caso. Revisa tus pistas antes de confirmar.';

  @override
  String get accuseConfirm => 'Confirmar acusación';

  @override
  String get revealTitle => 'Revelación';

  @override
  String get revealCorrect => 'Acertaste';

  @override
  String get revealWrong => 'Esta vez no';

  @override
  String get revealSolution => 'La solución';

  @override
  String get revealChain => 'La cadena de deducción';

  @override
  String get revealLies => 'Todas las mentiras';

  @override
  String revealLiesFor(Object name) {
    return '$name dijo:';
  }

  @override
  String revealTruth(Object truth) {
    return 'La verdad: $truth';
  }

  @override
  String get revealNoLies => 'Nadie mintió sobre esto.';

  @override
  String get revealMissed => 'Pistas que se te escaparon';

  @override
  String get revealNoneMissed => 'No se te escapó ninguna pista esencial.';

  @override
  String get revealPlayAgain => 'Jugar otro caso';

  @override
  String get revealBackHome => 'Volver al inicio';

  @override
  String get profileTitle => 'Perfil del detective';

  @override
  String get profileCasesPlayed => 'Casos jugados';

  @override
  String get profileSolved => 'Casos resueltos';

  @override
  String get profileAccuracy => 'Aciertos en las acusaciones';

  @override
  String get profileAdaptationTitle =>
      'Cómo se están adaptando los sospechosos a ti';

  @override
  String profileAdaptationBody(Object summary) {
    return '$summary';
  }

  @override
  String get profileEmpty => 'Juega tu primer caso para ver tus estadísticas.';

  @override
  String get profileErrorBody => 'No se pudo cargar tu perfil.';

  @override
  String get settingsTitle => 'Configuración';

  @override
  String get settingsSectionPlay => 'Juego';

  @override
  String get settingsVoiceMode => 'Modo voz';

  @override
  String get settingsVoiceModeBody => 'Desactivado, el juego usa solo texto.';

  @override
  String get settingsCaptions => 'Subtítulos siempre visibles';

  @override
  String get settingsFontSize => 'Tamaño de letra';

  @override
  String get settingsFontSample => 'Así se verá el texto del interrogatorio.';

  @override
  String get settingsDifficulty => 'Dificultad';

  @override
  String get difficultyEasy => 'Fácil';

  @override
  String get difficultyNormal => 'Normal';

  @override
  String get difficultyHard => 'Difícil';

  @override
  String get settingsSectionLanguage => 'Idioma';

  @override
  String get settingsLanguage => 'Idioma de la aplicación';

  @override
  String get settingsLanguageNote =>
      'El contenido de los casos todavía se genera en portugués.';

  @override
  String get settingsSectionDevice => 'Dispositivo';

  @override
  String get settingsPerformance => 'Perfil de rendimiento';

  @override
  String get settingsSectionPrivacy => 'Privacidad';

  @override
  String get settingsTelemetry => 'Enviar métricas de rendimiento';

  @override
  String get settingsTelemetryBody =>
      'Opcional. Solo números de rendimiento, nunca audio ni texto de las conversaciones.';

  @override
  String get settingsDeleteLearning => 'Borrar datos de aprendizaje';

  @override
  String get settingsDeleteConfirm =>
      '¿Borrar todo lo que los sospechosos aprendieron de ti? No se puede deshacer.';

  @override
  String get settingsDeleted => 'Datos de aprendizaje borrados';

  @override
  String get modelEar => 'Oído (voz)';

  @override
  String get modelMind => 'Mente (decisiones)';

  @override
  String get modelMouth => 'Boca (frases)';

  @override
  String get modelVoice => 'Voz (síntesis)';

  @override
  String get interrogateAudioReply => 'Respuesta en audio. Toca para leer.';

  @override
  String get profileAdaptationEmpty =>
      'Aún no hay datos suficientes para describir la adaptación.';

  @override
  String get settingsEngine => 'Motor';

  @override
  String get homeEngineScripted =>
      'Demostración: guion fijo, sin motor del dispositivo.';

  @override
  String get homeEngineControl =>
      'Motor del dispositivo, sin modelo de lenguaje: respuestas de control.';

  @override
  String homeEngineModel(Object boca) {
    return 'Motor del dispositivo. Boca: $boca.';
  }
}
