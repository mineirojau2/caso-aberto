import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'app_localizations_en.dart';
import 'app_localizations_es.dart';
import 'app_localizations_pt.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of AppLocalizations
/// returned by `AppLocalizations.of(context)`.
///
/// Applications need to include `AppLocalizations.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'l10n/app_localizations.dart';
///
/// return MaterialApp(
///   localizationsDelegates: AppLocalizations.localizationsDelegates,
///   supportedLocales: AppLocalizations.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the AppLocalizations.supportedLocales
/// property.
abstract class AppLocalizations {
  AppLocalizations(String locale)
    : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static AppLocalizations of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations)!;
  }

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
  /// and GlobalWidgetsLocalizations.delegate.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
        delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
      ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[
    Locale('en'),
    Locale('es'),
    Locale('pt'),
  ];

  /// No description provided for @appTitle.
  ///
  /// In pt, this message translates to:
  /// **'Caso Aberto'**
  String get appTitle;

  /// No description provided for @commonNext.
  ///
  /// In pt, this message translates to:
  /// **'Continuar'**
  String get commonNext;

  /// No description provided for @commonBack.
  ///
  /// In pt, this message translates to:
  /// **'Voltar'**
  String get commonBack;

  /// No description provided for @commonRetry.
  ///
  /// In pt, this message translates to:
  /// **'Tentar de novo'**
  String get commonRetry;

  /// No description provided for @commonCancel.
  ///
  /// In pt, this message translates to:
  /// **'Cancelar'**
  String get commonCancel;

  /// No description provided for @commonLoading.
  ///
  /// In pt, this message translates to:
  /// **'Carregando…'**
  String get commonLoading;

  /// No description provided for @commonErrorTitle.
  ///
  /// In pt, this message translates to:
  /// **'Algo deu errado'**
  String get commonErrorTitle;

  /// No description provided for @commonErrorBody.
  ///
  /// In pt, this message translates to:
  /// **'Não foi possível concluir. Verifique o motor e tente de novo.'**
  String get commonErrorBody;

  /// No description provided for @onboardingWelcomeTitle.
  ///
  /// In pt, this message translates to:
  /// **'Bem-vindo, detetive'**
  String get onboardingWelcomeTitle;

  /// No description provided for @onboardingWelcomeBody.
  ///
  /// In pt, this message translates to:
  /// **'Você vai interrogar suspeitos por voz ou por texto e descobrir quem cometeu o crime. Tudo roda no seu celular, sem internet.'**
  String get onboardingWelcomeBody;

  /// No description provided for @onboardingModelsTitle.
  ///
  /// In pt, this message translates to:
  /// **'Baixar os modelos'**
  String get onboardingModelsTitle;

  /// No description provided for @onboardingModelsBody.
  ///
  /// In pt, this message translates to:
  /// **'Os modelos de voz e de conversa somam {sizeMb} MB. O download acontece só uma vez.'**
  String onboardingModelsBody(Object sizeMb);

  /// No description provided for @onboardingModelsStart.
  ///
  /// In pt, this message translates to:
  /// **'Baixar agora'**
  String get onboardingModelsStart;

  /// No description provided for @onboardingModelsProgress.
  ///
  /// In pt, this message translates to:
  /// **'Baixando… {percent}%'**
  String onboardingModelsProgress(Object percent);

  /// No description provided for @onboardingModelsDone.
  ///
  /// In pt, this message translates to:
  /// **'Modelos prontos'**
  String get onboardingModelsDone;

  /// No description provided for @onboardingMicTitle.
  ///
  /// In pt, this message translates to:
  /// **'Testar o microfone'**
  String get onboardingMicTitle;

  /// No description provided for @onboardingMicBody.
  ///
  /// In pt, this message translates to:
  /// **'Fale uma frase curta. Se preferir, pule este passo e jogue só com texto.'**
  String get onboardingMicBody;

  /// No description provided for @onboardingMicTest.
  ///
  /// In pt, this message translates to:
  /// **'Testar microfone'**
  String get onboardingMicTest;

  /// No description provided for @onboardingMicOk.
  ///
  /// In pt, this message translates to:
  /// **'Microfone funcionando'**
  String get onboardingMicOk;

  /// No description provided for @onboardingMicFail.
  ///
  /// In pt, this message translates to:
  /// **'Não ouvi nada. Confira a permissão do microfone ou use o modo texto.'**
  String get onboardingMicFail;

  /// No description provided for @onboardingMicSkip.
  ///
  /// In pt, this message translates to:
  /// **'Usar só texto'**
  String get onboardingMicSkip;

  /// No description provided for @onboardingProfileTitle.
  ///
  /// In pt, this message translates to:
  /// **'Perfil do aparelho'**
  String get onboardingProfileTitle;

  /// No description provided for @onboardingProfileBody.
  ///
  /// In pt, this message translates to:
  /// **'Escolha quanto o jogo pode usar do aparelho. O automático é o recomendado.'**
  String get onboardingProfileBody;

  /// No description provided for @onboardingStart.
  ///
  /// In pt, this message translates to:
  /// **'Começar a jogar'**
  String get onboardingStart;

  /// No description provided for @profileAuto.
  ///
  /// In pt, this message translates to:
  /// **'Automático'**
  String get profileAuto;

  /// No description provided for @profileAutoDesc.
  ///
  /// In pt, this message translates to:
  /// **'O jogo escolhe conforme a memória e a temperatura do aparelho.'**
  String get profileAutoDesc;

  /// No description provided for @profileLow.
  ///
  /// In pt, this message translates to:
  /// **'Economia'**
  String get profileLow;

  /// No description provided for @profileLowDesc.
  ///
  /// In pt, this message translates to:
  /// **'Respostas mais curtas e menos animações.'**
  String get profileLowDesc;

  /// No description provided for @profileBalanced.
  ///
  /// In pt, this message translates to:
  /// **'Equilibrado'**
  String get profileBalanced;

  /// No description provided for @profileBalancedDesc.
  ///
  /// In pt, this message translates to:
  /// **'Boa qualidade com consumo moderado.'**
  String get profileBalancedDesc;

  /// No description provided for @profileHigh.
  ///
  /// In pt, this message translates to:
  /// **'Máximo'**
  String get profileHigh;

  /// No description provided for @profileHighDesc.
  ///
  /// In pt, this message translates to:
  /// **'Maior qualidade. Usa mais bateria.'**
  String get profileHighDesc;

  /// No description provided for @homeTitle.
  ///
  /// In pt, this message translates to:
  /// **'Caso Aberto'**
  String get homeTitle;

  /// No description provided for @homeNewCase.
  ///
  /// In pt, this message translates to:
  /// **'Novo caso'**
  String get homeNewCase;

  /// No description provided for @homeContinue.
  ///
  /// In pt, this message translates to:
  /// **'Continuar investigação'**
  String get homeContinue;

  /// No description provided for @homeNoCurrent.
  ///
  /// In pt, this message translates to:
  /// **'Nenhum caso em andamento.'**
  String get homeNoCurrent;

  /// No description provided for @homeHistory.
  ///
  /// In pt, this message translates to:
  /// **'Histórico de casos'**
  String get homeHistory;

  /// No description provided for @homeProfile.
  ///
  /// In pt, this message translates to:
  /// **'Perfil do detetive'**
  String get homeProfile;

  /// No description provided for @homeSettings.
  ///
  /// In pt, this message translates to:
  /// **'Configurações'**
  String get homeSettings;

  /// No description provided for @homeHistoryEmpty.
  ///
  /// In pt, this message translates to:
  /// **'Nenhum caso ainda'**
  String get homeHistoryEmpty;

  /// No description provided for @homeHistoryEmptyBody.
  ///
  /// In pt, this message translates to:
  /// **'Comece um novo caso e ele aparece aqui.'**
  String get homeHistoryEmptyBody;

  /// No description provided for @homeStatusOpen.
  ///
  /// In pt, this message translates to:
  /// **'Em andamento'**
  String get homeStatusOpen;

  /// No description provided for @homeStatusSolved.
  ///
  /// In pt, this message translates to:
  /// **'Resolvido'**
  String get homeStatusSolved;

  /// No description provided for @homeStatusWrong.
  ///
  /// In pt, this message translates to:
  /// **'Acusação errada'**
  String get homeStatusWrong;

  /// No description provided for @briefingTitle.
  ///
  /// In pt, this message translates to:
  /// **'Briefing do caso'**
  String get briefingTitle;

  /// No description provided for @briefingWhatTitle.
  ///
  /// In pt, this message translates to:
  /// **'O que aconteceu'**
  String get briefingWhatTitle;

  /// No description provided for @briefingWhereTitle.
  ///
  /// In pt, this message translates to:
  /// **'Onde'**
  String get briefingWhereTitle;

  /// No description provided for @briefingSuspectsTitle.
  ///
  /// In pt, this message translates to:
  /// **'Suspeitos'**
  String get briefingSuspectsTitle;

  /// No description provided for @briefingOpenBoard.
  ///
  /// In pt, this message translates to:
  /// **'Abrir quadro de investigação'**
  String get briefingOpenBoard;

  /// No description provided for @boardTitle.
  ///
  /// In pt, this message translates to:
  /// **'Quadro de investigação'**
  String get boardTitle;

  /// No description provided for @boardTabSuspects.
  ///
  /// In pt, this message translates to:
  /// **'Suspeitos'**
  String get boardTabSuspects;

  /// No description provided for @boardTabClues.
  ///
  /// In pt, this message translates to:
  /// **'Pistas'**
  String get boardTabClues;

  /// No description provided for @boardTabTimeline.
  ///
  /// In pt, this message translates to:
  /// **'Linha do tempo'**
  String get boardTabTimeline;

  /// No description provided for @boardTabNotes.
  ///
  /// In pt, this message translates to:
  /// **'Anotações'**
  String get boardTabNotes;

  /// No description provided for @boardCluesEmpty.
  ///
  /// In pt, this message translates to:
  /// **'Nenhuma pista ainda. Interrogue os suspeitos para descobrir.'**
  String get boardCluesEmpty;

  /// No description provided for @boardTimelineEmpty.
  ///
  /// In pt, this message translates to:
  /// **'A linha do tempo se monta conforme você descobre fatos.'**
  String get boardTimelineEmpty;

  /// No description provided for @boardNotesLabel.
  ///
  /// In pt, this message translates to:
  /// **'Suas anotações'**
  String get boardNotesLabel;

  /// No description provided for @boardNotesHint.
  ///
  /// In pt, this message translates to:
  /// **'Hipóteses, horários, contradições…'**
  String get boardNotesHint;

  /// No description provided for @boardInterrogate.
  ///
  /// In pt, this message translates to:
  /// **'Interrogar {name}'**
  String boardInterrogate(Object name);

  /// No description provided for @boardAccuse.
  ///
  /// In pt, this message translates to:
  /// **'Fazer acusação'**
  String get boardAccuse;

  /// No description provided for @boardCluesCount.
  ///
  /// In pt, this message translates to:
  /// **'{count, plural, =0{Nenhuma pista} =1{1 pista} other{{count} pistas}}'**
  String boardCluesCount(num count);

  /// No description provided for @boardErrorBody.
  ///
  /// In pt, this message translates to:
  /// **'Não foi possível carregar o caso.'**
  String get boardErrorBody;

  /// No description provided for @interrogateTitle.
  ///
  /// In pt, this message translates to:
  /// **'Interrogatório: {name}'**
  String interrogateTitle(Object name);

  /// No description provided for @interrogateListening.
  ///
  /// In pt, this message translates to:
  /// **'Ouvindo você'**
  String get interrogateListening;

  /// No description provided for @interrogateSpeaking.
  ///
  /// In pt, this message translates to:
  /// **'Respondendo'**
  String get interrogateSpeaking;

  /// No description provided for @interrogateThinking.
  ///
  /// In pt, this message translates to:
  /// **'Pensando…'**
  String get interrogateThinking;

  /// No description provided for @interrogateIdle.
  ///
  /// In pt, this message translates to:
  /// **'Pronto para ouvir'**
  String get interrogateIdle;

  /// No description provided for @interrogateMicStart.
  ///
  /// In pt, this message translates to:
  /// **'Falar'**
  String get interrogateMicStart;

  /// No description provided for @interrogateMicStop.
  ///
  /// In pt, this message translates to:
  /// **'Parar e enviar'**
  String get interrogateMicStop;

  /// No description provided for @interrogateMicHint.
  ///
  /// In pt, this message translates to:
  /// **'Toque para falar e toque de novo para enviar.'**
  String get interrogateMicHint;

  /// No description provided for @interrogateTextHint.
  ///
  /// In pt, this message translates to:
  /// **'Digite sua pergunta'**
  String get interrogateTextHint;

  /// No description provided for @interrogateSend.
  ///
  /// In pt, this message translates to:
  /// **'Enviar'**
  String get interrogateSend;

  /// No description provided for @interrogateShowClue.
  ///
  /// In pt, this message translates to:
  /// **'Mostrar pista'**
  String get interrogateShowClue;

  /// No description provided for @interrogateConfront.
  ///
  /// In pt, this message translates to:
  /// **'Confrontar com pista'**
  String get interrogateConfront;

  /// No description provided for @interrogateCluePickTitle.
  ///
  /// In pt, this message translates to:
  /// **'Qual pista mostrar?'**
  String get interrogateCluePickTitle;

  /// No description provided for @interrogateNoCluesToShow.
  ///
  /// In pt, this message translates to:
  /// **'Você ainda não tem pistas para mostrar.'**
  String get interrogateNoCluesToShow;

  /// No description provided for @interrogateCaptions.
  ///
  /// In pt, this message translates to:
  /// **'Legendas'**
  String get interrogateCaptions;

  /// No description provided for @interrogateTextMode.
  ///
  /// In pt, this message translates to:
  /// **'Modo texto'**
  String get interrogateTextMode;

  /// No description provided for @interrogateTranscriptEmpty.
  ///
  /// In pt, this message translates to:
  /// **'Comece perguntando algo ao suspeito.'**
  String get interrogateTranscriptEmpty;

  /// No description provided for @interrogateYou.
  ///
  /// In pt, this message translates to:
  /// **'Você'**
  String get interrogateYou;

  /// No description provided for @interrogateNewClue.
  ///
  /// In pt, this message translates to:
  /// **'Nova pista: {title}'**
  String interrogateNewClue(Object title);

  /// No description provided for @interrogateSendError.
  ///
  /// In pt, this message translates to:
  /// **'Não consegui a resposta. Tente de novo.'**
  String get interrogateSendError;

  /// No description provided for @interrogateMicError.
  ///
  /// In pt, this message translates to:
  /// **'Não consegui ouvir. Tente de novo ou use o texto.'**
  String get interrogateMicError;

  /// No description provided for @interrogateToneLabel.
  ///
  /// In pt, this message translates to:
  /// **'Tom aparente: {label}'**
  String interrogateToneLabel(Object label);

  /// No description provided for @emotionNeutral.
  ///
  /// In pt, this message translates to:
  /// **'neutro'**
  String get emotionNeutral;

  /// No description provided for @emotionNervous.
  ///
  /// In pt, this message translates to:
  /// **'inquieto'**
  String get emotionNervous;

  /// No description provided for @emotionAngry.
  ///
  /// In pt, this message translates to:
  /// **'irritado'**
  String get emotionAngry;

  /// No description provided for @emotionCalm.
  ///
  /// In pt, this message translates to:
  /// **'calmo'**
  String get emotionCalm;

  /// No description provided for @emotionSad.
  ///
  /// In pt, this message translates to:
  /// **'abatido'**
  String get emotionSad;

  /// No description provided for @emotionAmused.
  ///
  /// In pt, this message translates to:
  /// **'divertido'**
  String get emotionAmused;

  /// No description provided for @accuseTitle.
  ///
  /// In pt, this message translates to:
  /// **'Acusação'**
  String get accuseTitle;

  /// No description provided for @accuseChooseSuspect.
  ///
  /// In pt, this message translates to:
  /// **'Quem é o culpado?'**
  String get accuseChooseSuspect;

  /// No description provided for @accuseChooseClues.
  ///
  /// In pt, this message translates to:
  /// **'Quais pistas provam isso?'**
  String get accuseChooseClues;

  /// No description provided for @accuseNoClues.
  ///
  /// In pt, this message translates to:
  /// **'Você ainda não tem pistas.'**
  String get accuseNoClues;

  /// No description provided for @accuseSelectedCount.
  ///
  /// In pt, this message translates to:
  /// **'{count, plural, =0{Nenhuma pista selecionada} =1{1 pista selecionada} other{{count} pistas selecionadas}}'**
  String accuseSelectedCount(num count);

  /// No description provided for @accuseWarning.
  ///
  /// In pt, this message translates to:
  /// **'Uma acusação errada encerra o caso. Confira as pistas antes de confirmar.'**
  String get accuseWarning;

  /// No description provided for @accuseConfirm.
  ///
  /// In pt, this message translates to:
  /// **'Confirmar acusação'**
  String get accuseConfirm;

  /// No description provided for @revealTitle.
  ///
  /// In pt, this message translates to:
  /// **'Revelação'**
  String get revealTitle;

  /// No description provided for @revealCorrect.
  ///
  /// In pt, this message translates to:
  /// **'Você acertou'**
  String get revealCorrect;

  /// No description provided for @revealWrong.
  ///
  /// In pt, this message translates to:
  /// **'Não foi dessa vez'**
  String get revealWrong;

  /// No description provided for @revealSolution.
  ///
  /// In pt, this message translates to:
  /// **'A solução'**
  String get revealSolution;

  /// No description provided for @revealChain.
  ///
  /// In pt, this message translates to:
  /// **'A cadeia de dedução'**
  String get revealChain;

  /// No description provided for @revealLies.
  ///
  /// In pt, this message translates to:
  /// **'Todas as mentiras'**
  String get revealLies;

  /// No description provided for @revealLiesFor.
  ///
  /// In pt, this message translates to:
  /// **'{name} disse:'**
  String revealLiesFor(Object name);

  /// No description provided for @revealTruth.
  ///
  /// In pt, this message translates to:
  /// **'A verdade: {truth}'**
  String revealTruth(Object truth);

  /// No description provided for @revealNoLies.
  ///
  /// In pt, this message translates to:
  /// **'Ninguém mentiu sobre isso.'**
  String get revealNoLies;

  /// No description provided for @revealMissed.
  ///
  /// In pt, this message translates to:
  /// **'Pistas que você deixou passar'**
  String get revealMissed;

  /// No description provided for @revealNoneMissed.
  ///
  /// In pt, this message translates to:
  /// **'Você não deixou passar nenhuma pista essencial.'**
  String get revealNoneMissed;

  /// No description provided for @revealPlayAgain.
  ///
  /// In pt, this message translates to:
  /// **'Jogar outro caso'**
  String get revealPlayAgain;

  /// No description provided for @revealBackHome.
  ///
  /// In pt, this message translates to:
  /// **'Voltar ao início'**
  String get revealBackHome;

  /// No description provided for @profileTitle.
  ///
  /// In pt, this message translates to:
  /// **'Perfil do detetive'**
  String get profileTitle;

  /// No description provided for @profileCasesPlayed.
  ///
  /// In pt, this message translates to:
  /// **'Casos jogados'**
  String get profileCasesPlayed;

  /// No description provided for @profileSolved.
  ///
  /// In pt, this message translates to:
  /// **'Casos resolvidos'**
  String get profileSolved;

  /// No description provided for @profileAccuracy.
  ///
  /// In pt, this message translates to:
  /// **'Acertos nas acusações'**
  String get profileAccuracy;

  /// No description provided for @profileAdaptationTitle.
  ///
  /// In pt, this message translates to:
  /// **'Como os suspeitos estão se adaptando a você'**
  String get profileAdaptationTitle;

  /// No description provided for @profileAdaptationBody.
  ///
  /// In pt, this message translates to:
  /// **'{summary}'**
  String profileAdaptationBody(Object summary);

  /// No description provided for @profileEmpty.
  ///
  /// In pt, this message translates to:
  /// **'Jogue seu primeiro caso para ver suas estatísticas.'**
  String get profileEmpty;

  /// No description provided for @profileErrorBody.
  ///
  /// In pt, this message translates to:
  /// **'Não foi possível carregar seu perfil.'**
  String get profileErrorBody;

  /// No description provided for @settingsTitle.
  ///
  /// In pt, this message translates to:
  /// **'Configurações'**
  String get settingsTitle;

  /// No description provided for @settingsSectionPlay.
  ///
  /// In pt, this message translates to:
  /// **'Jogo'**
  String get settingsSectionPlay;

  /// No description provided for @settingsVoiceMode.
  ///
  /// In pt, this message translates to:
  /// **'Modo voz'**
  String get settingsVoiceMode;

  /// No description provided for @settingsVoiceModeBody.
  ///
  /// In pt, this message translates to:
  /// **'Desligado, o jogo usa só texto.'**
  String get settingsVoiceModeBody;

  /// No description provided for @settingsCaptions.
  ///
  /// In pt, this message translates to:
  /// **'Legendas sempre visíveis'**
  String get settingsCaptions;

  /// No description provided for @settingsFontSize.
  ///
  /// In pt, this message translates to:
  /// **'Tamanho da fonte'**
  String get settingsFontSize;

  /// No description provided for @settingsFontSample.
  ///
  /// In pt, this message translates to:
  /// **'Assim o texto do interrogatório aparece na tela.'**
  String get settingsFontSample;

  /// No description provided for @settingsDifficulty.
  ///
  /// In pt, this message translates to:
  /// **'Dificuldade'**
  String get settingsDifficulty;

  /// No description provided for @difficultyEasy.
  ///
  /// In pt, this message translates to:
  /// **'Fácil'**
  String get difficultyEasy;

  /// No description provided for @difficultyNormal.
  ///
  /// In pt, this message translates to:
  /// **'Normal'**
  String get difficultyNormal;

  /// No description provided for @difficultyHard.
  ///
  /// In pt, this message translates to:
  /// **'Difícil'**
  String get difficultyHard;

  /// No description provided for @settingsSectionLanguage.
  ///
  /// In pt, this message translates to:
  /// **'Idioma'**
  String get settingsSectionLanguage;

  /// No description provided for @settingsLanguage.
  ///
  /// In pt, this message translates to:
  /// **'Idioma do aplicativo'**
  String get settingsLanguage;

  /// No description provided for @settingsLanguageNote.
  ///
  /// In pt, this message translates to:
  /// **'Os casos ainda são gerados em português.'**
  String get settingsLanguageNote;

  /// No description provided for @settingsSectionDevice.
  ///
  /// In pt, this message translates to:
  /// **'Aparelho'**
  String get settingsSectionDevice;

  /// No description provided for @settingsPerformance.
  ///
  /// In pt, this message translates to:
  /// **'Perfil de desempenho'**
  String get settingsPerformance;

  /// No description provided for @settingsSectionPrivacy.
  ///
  /// In pt, this message translates to:
  /// **'Privacidade'**
  String get settingsSectionPrivacy;

  /// No description provided for @settingsTelemetry.
  ///
  /// In pt, this message translates to:
  /// **'Enviar métricas de desempenho'**
  String get settingsTelemetry;

  /// No description provided for @settingsTelemetryBody.
  ///
  /// In pt, this message translates to:
  /// **'Opcional. Só números de desempenho, nunca áudio ou texto das conversas.'**
  String get settingsTelemetryBody;

  /// No description provided for @settingsDeleteLearning.
  ///
  /// In pt, this message translates to:
  /// **'Apagar dados de aprendizado'**
  String get settingsDeleteLearning;

  /// No description provided for @settingsDeleteConfirm.
  ///
  /// In pt, this message translates to:
  /// **'Apagar tudo o que os suspeitos aprenderam sobre você? Não dá para desfazer.'**
  String get settingsDeleteConfirm;

  /// No description provided for @settingsDeleted.
  ///
  /// In pt, this message translates to:
  /// **'Dados de aprendizado apagados'**
  String get settingsDeleted;

  /// No description provided for @modelEar.
  ///
  /// In pt, this message translates to:
  /// **'Ouvido (fala)'**
  String get modelEar;

  /// No description provided for @modelMind.
  ///
  /// In pt, this message translates to:
  /// **'Mente (decisões)'**
  String get modelMind;

  /// No description provided for @modelMouth.
  ///
  /// In pt, this message translates to:
  /// **'Boca (falas)'**
  String get modelMouth;

  /// No description provided for @modelVoice.
  ///
  /// In pt, this message translates to:
  /// **'Voz (síntese)'**
  String get modelVoice;

  /// No description provided for @interrogateAudioReply.
  ///
  /// In pt, this message translates to:
  /// **'Resposta em áudio. Toque para ler.'**
  String get interrogateAudioReply;

  /// No description provided for @profileAdaptationEmpty.
  ///
  /// In pt, this message translates to:
  /// **'Dados insuficientes para descrever a adaptação ainda.'**
  String get profileAdaptationEmpty;

  /// No description provided for @settingsEngine.
  ///
  /// In pt, this message translates to:
  /// **'Motor'**
  String get settingsEngine;

  /// No description provided for @homeEngineScripted.
  ///
  /// In pt, this message translates to:
  /// **'Demonstração: roteiro fixo, sem motor do aparelho.'**
  String get homeEngineScripted;

  /// No description provided for @homeEngineControl.
  ///
  /// In pt, this message translates to:
  /// **'Motor do aparelho, sem modelo de linguagem: falas de controle.'**
  String get homeEngineControl;

  /// No description provided for @homeEngineModel.
  ///
  /// In pt, this message translates to:
  /// **'Motor do aparelho. Boca: {boca}.'**
  String homeEngineModel(Object boca);
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  Future<AppLocalizations> load(Locale locale) {
    return SynchronousFuture<AppLocalizations>(lookupAppLocalizations(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['en', 'es', 'pt'].contains(locale.languageCode);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

AppLocalizations lookupAppLocalizations(Locale locale) {
  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'en':
      return AppLocalizationsEn();
    case 'es':
      return AppLocalizationsEs();
    case 'pt':
      return AppLocalizationsPt();
  }

  throw FlutterError(
    'AppLocalizations.delegate failed to load unsupported locale "$locale". This is likely '
    'an issue with the localizations generation tool. Please file an issue '
    'on GitHub with a reproducible sample app and the gen-l10n configuration '
    'that was used.',
  );
}
