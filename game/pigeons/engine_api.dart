// Pigeon definition of the platform channel between the Flutter game and the Imaginarium
// engine on Android (CLAUDE.md, section 4.1). Regenerate with `make game-pigeon` (or
// `dart run pigeon --input pigeons/engine_api.dart` from game/). Do not edit the generated files.
import 'package:pigeon/pigeon.dart';

@ConfigurePigeon(
  PigeonOptions(
    dartOut: 'lib/engine/native/engine_api.g.dart',
    kotlinOut: 'android/app/src/main/kotlin/dev/imaginarium/game/EngineApi.g.kt',
    kotlinOptions: KotlinOptions(package: 'dev.imaginarium.game'),
  ),
)
/// What the native engine is able to do in this build, and which Boca is in use.
class EngineInfoMsg {
  EngineInfoMsg({required this.bocaOnDevice, required this.bocaName});

  /// True when the on-phone language model file is present and loaded (llama.cpp).
  /// False means the template control replies are in use.
  bool bocaOnDevice;
  String bocaName;
}

class ModelStatusMsg {
  ModelStatusMsg({required this.id, required this.sizeMb, required this.installed});

  String id;
  int sizeMb;
  bool installed;
}

class SuspectMsg {
  SuspectMsg({required this.id, required this.name, required this.role, required this.description});

  String id;
  String name;
  String role;
  String description;
}

class TranscriptLineMsg {
  TranscriptLineMsg({required this.fromPlayer, required this.text, this.emotion});

  bool fromPlayer;
  String text;

  /// Emotion label (neutral, nervous, angry, calm, sad, amused), or null for the player's lines.
  /// Lines where the suspect lied always carry "neutral", so the tone never gives the lie away.
  String? emotion;
}

class CaseSummaryMsg {
  CaseSummaryMsg({required this.id, required this.title, required this.status});

  String id;
  String title;
  String status;
}

class CaseMsg {
  CaseMsg({
    required this.id,
    required this.title,
    required this.what,
    required this.where,
    required this.suspects,
    required this.transcripts,
    required this.status,
  });

  String id;
  String title;
  String what;
  String where;
  List<SuspectMsg> suspects;
  Map<String, List<TranscriptLineMsg>> transcripts;
  String status;
}

class VerdictMsg {
  VerdictMsg({required this.correct, required this.status});

  bool correct;
  String status;
}

class LieMsg {
  LieMsg({required this.suspectId, required this.said, required this.truth});

  String suspectId;
  String said;
  String truth;
}

class RevealMsg {
  RevealMsg({
    required this.culpritId,
    required this.solution,
    required this.deductionChain,
    required this.lies,
  });

  String culpritId;
  String solution;
  List<String> deductionChain;
  List<LieMsg> lies;
}

class ProfileMsg {
  ProfileMsg({
    required this.casesPlayed,
    required this.casesSolved,
    required this.accusations,
    required this.correctAccusations,
    this.adaptationSummary,
  });

  int casesPlayed;
  int casesSolved;
  int accusations;
  int correctAccusations;
  String? adaptationSummary;
}

// Every call runs on the engine's worker thread (model loading and generation take seconds), so
// the Kotlin side answers through a callback.
@HostApi()
abstract class GameHostApi {
  @async
  EngineInfoMsg engineInfo();

  @async
  List<ModelStatusMsg> modelStatus();

  @async
  List<CaseSummaryMsg> listCases();

  @async
  CaseSummaryMsg? currentCase();

  /// Creates the case of this build (the bundled generated document) and makes it current.
  @async
  CaseMsg startCase(String difficulty);

  @async
  CaseMsg loadCase(String caseId);

  /// Plays the scripted question for [suspectId] and returns the suspect's reply.
  @async
  TranscriptLineMsg ask(String caseId, String suspectId, String text);

  @async
  VerdictMsg accuse(String caseId, String suspectId);

  @async
  RevealMsg reveal(String caseId);

  @async
  ProfileMsg profile();

  @async
  void deleteLearningData();
}
