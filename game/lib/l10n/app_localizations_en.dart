// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for English (`en`).
class AppLocalizationsEn extends AppLocalizations {
  AppLocalizationsEn([String locale = 'en']) : super(locale);

  @override
  String get appTitle => 'Open Case';

  @override
  String get commonNext => 'Continue';

  @override
  String get commonBack => 'Back';

  @override
  String get commonRetry => 'Try again';

  @override
  String get commonCancel => 'Cancel';

  @override
  String get commonLoading => 'Loading…';

  @override
  String get commonErrorTitle => 'Something went wrong';

  @override
  String get commonErrorBody =>
      'We couldn\'t finish that. Check the engine and try again.';

  @override
  String get onboardingWelcomeTitle => 'Welcome, detective';

  @override
  String get onboardingWelcomeBody =>
      'You will question suspects by voice or text and find out who committed the crime. Everything runs on your phone, with no internet.';

  @override
  String get onboardingModelsTitle => 'Download the models';

  @override
  String onboardingModelsBody(Object sizeMb) {
    return 'The voice and conversation models total $sizeMb MB. The download happens only once.';
  }

  @override
  String get onboardingModelsStart => 'Download now';

  @override
  String onboardingModelsProgress(Object percent) {
    return 'Downloading… $percent%';
  }

  @override
  String get onboardingModelsDone => 'Models ready';

  @override
  String get onboardingMicTitle => 'Test the microphone';

  @override
  String get onboardingMicBody =>
      'Say a short sentence. If you prefer, skip this step and play with text only.';

  @override
  String get onboardingMicTest => 'Test microphone';

  @override
  String get onboardingMicOk => 'Microphone is working';

  @override
  String get onboardingMicFail =>
      'I didn\'t hear anything. Check the microphone permission or use text mode.';

  @override
  String get onboardingMicSkip => 'Use text only';

  @override
  String get onboardingProfileTitle => 'Device profile';

  @override
  String get onboardingProfileBody =>
      'Choose how much of the device the game may use. Automatic is recommended.';

  @override
  String get onboardingStart => 'Start playing';

  @override
  String get profileAuto => 'Automatic';

  @override
  String get profileAutoDesc =>
      'The game chooses based on the device\'s memory and temperature.';

  @override
  String get profileLow => 'Battery saver';

  @override
  String get profileLowDesc => 'Shorter replies and fewer animations.';

  @override
  String get profileBalanced => 'Balanced';

  @override
  String get profileBalancedDesc => 'Good quality with moderate battery use.';

  @override
  String get profileHigh => 'Maximum';

  @override
  String get profileHighDesc => 'Highest quality. Uses more battery.';

  @override
  String get homeTitle => 'Open Case';

  @override
  String get homeNewCase => 'New case';

  @override
  String get homeContinue => 'Continue investigation';

  @override
  String get homeNoCurrent => 'No case in progress.';

  @override
  String get homeHistory => 'Case history';

  @override
  String get homeProfile => 'Detective profile';

  @override
  String get homeSettings => 'Settings';

  @override
  String get homeHistoryEmpty => 'No cases yet';

  @override
  String get homeHistoryEmptyBody =>
      'Start a new case and it will show up here.';

  @override
  String get homeStatusOpen => 'In progress';

  @override
  String get homeStatusSolved => 'Solved';

  @override
  String get homeStatusWrong => 'Wrong accusation';

  @override
  String get briefingTitle => 'Case briefing';

  @override
  String get briefingWhatTitle => 'What happened';

  @override
  String get briefingWhereTitle => 'Where';

  @override
  String get briefingSuspectsTitle => 'Suspects';

  @override
  String get briefingOpenBoard => 'Open investigation board';

  @override
  String get boardTitle => 'Investigation board';

  @override
  String get boardTabSuspects => 'Suspects';

  @override
  String get boardTabClues => 'Clues';

  @override
  String get boardTabTimeline => 'Timeline';

  @override
  String get boardTabNotes => 'Notes';

  @override
  String get boardCluesEmpty =>
      'No clues yet. Question the suspects to find some.';

  @override
  String get boardTimelineEmpty =>
      'The timeline builds up as you uncover facts.';

  @override
  String get boardNotesLabel => 'Your notes';

  @override
  String get boardNotesHint => 'Hypotheses, times, contradictions…';

  @override
  String boardInterrogate(Object name) {
    return 'Question $name';
  }

  @override
  String get boardAccuse => 'Make an accusation';

  @override
  String boardCluesCount(num count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count clues',
      one: '1 clue',
      zero: 'No clues',
    );
    return '$_temp0';
  }

  @override
  String get boardErrorBody => 'We couldn\'t load the case.';

  @override
  String interrogateTitle(Object name) {
    return 'Questioning: $name';
  }

  @override
  String get interrogateListening => 'Listening to you';

  @override
  String get interrogateSpeaking => 'Answering';

  @override
  String get interrogateThinking => 'Thinking…';

  @override
  String get interrogateIdle => 'Ready to listen';

  @override
  String get interrogateMicStart => 'Speak';

  @override
  String get interrogateMicStop => 'Stop and send';

  @override
  String get interrogateMicHint => 'Tap to speak and tap again to send.';

  @override
  String get interrogateTextHint => 'Type your question';

  @override
  String get interrogateSend => 'Send';

  @override
  String get interrogateShowClue => 'Show clue';

  @override
  String get interrogateConfront => 'Confront with clue';

  @override
  String get interrogateCluePickTitle => 'Which clue to show?';

  @override
  String get interrogateNoCluesToShow =>
      'You don\'t have any clues to show yet.';

  @override
  String get interrogateCaptions => 'Captions';

  @override
  String get interrogateTextMode => 'Text mode';

  @override
  String get interrogateTranscriptEmpty =>
      'Start by asking the suspect something.';

  @override
  String get interrogateYou => 'You';

  @override
  String interrogateNewClue(Object title) {
    return 'New clue: $title';
  }

  @override
  String get interrogateSendError => 'I couldn\'t get a reply. Try again.';

  @override
  String get interrogateMicError =>
      'I couldn\'t hear you. Try again or use text.';

  @override
  String interrogateToneLabel(Object label) {
    return 'Apparent tone: $label';
  }

  @override
  String get emotionNeutral => 'neutral';

  @override
  String get emotionNervous => 'uneasy';

  @override
  String get emotionAngry => 'irritated';

  @override
  String get emotionCalm => 'calm';

  @override
  String get emotionSad => 'downcast';

  @override
  String get emotionAmused => 'amused';

  @override
  String get accuseTitle => 'Accusation';

  @override
  String get accuseChooseSuspect => 'Who is guilty?';

  @override
  String get accuseChooseClues => 'Which clues prove it?';

  @override
  String get accuseNoClues => 'You don\'t have any clues yet.';

  @override
  String accuseSelectedCount(num count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count clues selected',
      one: '1 clue selected',
      zero: 'No clues selected',
    );
    return '$_temp0';
  }

  @override
  String get accuseWarning =>
      'A wrong accusation ends the case. Check your clues before confirming.';

  @override
  String get accuseConfirm => 'Confirm accusation';

  @override
  String get revealTitle => 'Reveal';

  @override
  String get revealCorrect => 'You got it right';

  @override
  String get revealWrong => 'Not this time';

  @override
  String get revealSolution => 'The solution';

  @override
  String get revealChain => 'The chain of deduction';

  @override
  String get revealLies => 'Every lie';

  @override
  String revealLiesFor(Object name) {
    return '$name said:';
  }

  @override
  String revealTruth(Object truth) {
    return 'The truth: $truth';
  }

  @override
  String get revealNoLies => 'Nobody lied about this.';

  @override
  String get revealMissed => 'Clues you missed';

  @override
  String get revealNoneMissed => 'You didn\'t miss any essential clue.';

  @override
  String get revealPlayAgain => 'Play another case';

  @override
  String get revealBackHome => 'Back to start';

  @override
  String get profileTitle => 'Detective profile';

  @override
  String get profileCasesPlayed => 'Cases played';

  @override
  String get profileSolved => 'Cases solved';

  @override
  String get profileAccuracy => 'Accusation accuracy';

  @override
  String get profileAdaptationTitle => 'How the suspects are adapting to you';

  @override
  String profileAdaptationBody(Object summary) {
    return '$summary';
  }

  @override
  String get profileEmpty => 'Play your first case to see your stats.';

  @override
  String get profileErrorBody => 'We couldn\'t load your profile.';

  @override
  String get settingsTitle => 'Settings';

  @override
  String get settingsSectionPlay => 'Play';

  @override
  String get settingsVoiceMode => 'Voice mode';

  @override
  String get settingsVoiceModeBody => 'When off, the game uses text only.';

  @override
  String get settingsCaptions => 'Always show captions';

  @override
  String get settingsFontSize => 'Font size';

  @override
  String get settingsFontSample =>
      'This is how the questioning text will look.';

  @override
  String get settingsDifficulty => 'Difficulty';

  @override
  String get difficultyEasy => 'Easy';

  @override
  String get difficultyNormal => 'Normal';

  @override
  String get difficultyHard => 'Hard';

  @override
  String get settingsSectionLanguage => 'Language';

  @override
  String get settingsLanguage => 'App language';

  @override
  String get settingsLanguageNote =>
      'Case content is still generated in Portuguese.';

  @override
  String get settingsSectionDevice => 'Device';

  @override
  String get settingsPerformance => 'Performance profile';

  @override
  String get settingsSectionPrivacy => 'Privacy';

  @override
  String get settingsTelemetry => 'Send performance metrics';

  @override
  String get settingsTelemetryBody =>
      'Optional. Only performance numbers, never audio or conversation text.';

  @override
  String get settingsDeleteLearning => 'Delete learning data';

  @override
  String get settingsDeleteConfirm =>
      'Delete everything the suspects have learned about you? This cannot be undone.';

  @override
  String get settingsDeleted => 'Learning data deleted';

  @override
  String get modelEar => 'Ear (speech)';

  @override
  String get modelMind => 'Mind (decisions)';

  @override
  String get modelMouth => 'Mouth (lines)';

  @override
  String get modelVoice => 'Voice (synthesis)';

  @override
  String get interrogateAudioReply => 'Audio reply. Tap to read.';

  @override
  String get profileAdaptationEmpty =>
      'Not enough data yet to describe how they adapt.';

  @override
  String get settingsEngine => 'Engine';

  @override
  String get homeEngineScripted => 'Demo: fixed script, no on-device engine.';

  @override
  String get homeEngineControl =>
      'On-device engine, no language model: control replies.';

  @override
  String homeEngineModel(Object boca) {
    return 'On-device engine. Boca: $boca.';
  }
}
