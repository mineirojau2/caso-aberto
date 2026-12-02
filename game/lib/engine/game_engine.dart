/// The boundary between the game UI and the Imaginariun engine.
///
/// The screens only talk to [GameEngine]. Today the app wires in
/// `ScriptedGameEngine` (see scripted_game_engine.dart). When the real engine
/// is ready, a Pigeon- or FFI-backed implementation replaces it without
/// touching the screens. Nothing here performs network calls.
library;

/// Emotion labels, mirroring `DialogAct.emotion.label` in schemas/dialog_act.schema.json.
enum Emotion { neutral, nervous, angry, calm, sad, amused }

/// Difficulty, chosen in settings and applied when a case is generated.
enum CaseDifficulty { easy, normal, hard }

/// Device performance profile, chosen during onboarding and in settings.
enum PerformanceProfile { automatic, economy, balanced, maximum }

/// Status of a case as stored on the device.
enum CaseStatus { open, solved, wrongAccusation }

/// What the engine is running on, for the status shown to the player.
class EngineInfo {
  const EngineInfo({
    required this.native,
    required this.bocaOnDevice,
    required this.bocaName,
  });

  /// True when the Android engine answered. False for the scripted stand-in.
  final bool native;

  /// True when the language model file is on the phone and loaded.
  final bool bocaOnDevice;

  /// Name of the Boca in use, or of the control replies when there is no model.
  final String bocaName;
}

/// Size and install state of one model package.
class ModelInfo {
  const ModelInfo({
    required this.id,
    required this.sizeMb,
    required this.installed,
  });

  final String id;
  final int sizeMb;
  final bool installed;
}

/// A short case listed in the history.
class CaseSummary {
  const CaseSummary({
    required this.id,
    required this.title,
    required this.status,
  });

  final String id;
  final String title;
  final CaseStatus status;
}

class Suspect {
  const Suspect({
    required this.id,
    required this.name,
    required this.role,
    required this.description,
  });

  final String id;
  final String name;
  final String role;
  final String description;
}

class Clue {
  const Clue({
    required this.id,
    required this.title,
    required this.description,
  });

  final String id;
  final String title;
  final String description;
}

/// What the player sees before the interrogation.
class CaseBriefing {
  const CaseBriefing({
    required this.title,
    required this.what,
    required this.where,
    required this.suspects,
  });

  final String title;
  final String what;
  final String where;
  final List<Suspect> suspects;
}

/// Progress of one case: the briefing plus what the player has found so far.
class CaseFile {
  const CaseFile({
    required this.id,
    required this.briefing,
    required this.clues,
    required this.foundClueIds,
    required this.timeline,
    required this.transcripts,
    required this.status,
  });

  final String id;
  final CaseBriefing briefing;

  /// Every clue in the case. The UI shows only those in [foundClueIds].
  final List<Clue> clues;
  final List<String> foundClueIds;

  /// Short facts in the order they were uncovered.
  final List<String> timeline;

  /// Transcript lines keyed by suspect id.
  final Map<String, List<TranscriptLine>> transcripts;
  final CaseStatus status;

  List<Clue> get foundClues =>
      clues.where((c) => foundClueIds.contains(c.id)).toList();
}

/// One line of an interrogation. `fromPlayer` false means the suspect spoke.
class TranscriptLine {
  const TranscriptLine({
    required this.fromPlayer,
    required this.text,
    this.emotion,
  });

  final bool fromPlayer;
  final String text;

  /// Subtle tone shown next to suspect lines. It never reveals whether they lied.
  final Emotion? emotion;
}

/// The suspect's reply to a question or to a confrontation.
class SuspectTurn {
  const SuspectTurn({required this.line, this.newClue});

  final TranscriptLine line;

  /// A clue unlocked by this turn, if any.
  final Clue? newClue;
}

class Verdict {
  const Verdict({required this.correct, required this.status});

  final bool correct;
  final CaseStatus status;
}

class Lie {
  const Lie({required this.suspectId, required this.said, required this.truth});

  final String suspectId;
  final String said;
  final String truth;
}

/// Full solution, shown after the verdict.
class CaseReveal {
  const CaseReveal({
    required this.culpritId,
    required this.solution,
    required this.deductionChain,
    required this.lies,
    required this.missedClueIds,
  });

  final String culpritId;
  final String solution;
  final List<String> deductionChain;
  final List<Lie> lies;

  /// Essential clues the player never found.
  final List<String> missedClueIds;
}

class DetectiveProfile {
  const DetectiveProfile({
    required this.casesPlayed,
    required this.casesSolved,
    required this.accusations,
    required this.correctAccusations,
    required this.adaptationSummary,
  });

  final int casesPlayed;
  final int casesSolved;
  final int accusations;
  final int correctAccusations;

  /// Null when there is not enough data to describe adaptation yet.
  final String? adaptationSummary;
}

/// Thrown by the engine. The UI shows an error state with a retry action.
class GameEngineException implements Exception {
  const GameEngineException(this.message);

  final String message;

  @override
  String toString() => 'GameEngineException: $message';
}

abstract class GameEngine {
  /// Whether the native engine answered, and which Boca is in use.
  Future<EngineInfo> info();

  /// Models the app needs, and whether each one is already installed.
  Future<List<ModelInfo>> modelStatus();

  /// Downloads missing models. Emits progress from 0.0 to 1.0.
  Stream<double> downloadModels();

  /// Listens briefly and reports whether the microphone picked up speech.
  Future<bool> testMicrophone();

  /// Case history, most recent first. Empty when the player has no cases.
  Future<List<CaseSummary>> listCases();

  /// The case still open, or null when there is none.
  Future<CaseSummary?> currentCase();

  /// Generates a new case and makes it current.
  Future<CaseFile> startCase(CaseDifficulty difficulty);

  Future<CaseFile> loadCase(String caseId);

  /// Asks a suspect a typed or transcribed question.
  Future<SuspectTurn> ask({
    required String caseId,
    required String suspectId,
    required String text,
  });

  /// Returns what the player said after a push-to-talk recording.
  Future<String> transcribeRecording();

  /// Shows one of the player's clues to a suspect.
  Future<SuspectTurn> confront({
    required String caseId,
    required String suspectId,
    required String clueId,
  });

  Future<Verdict> accuse({
    required String caseId,
    required String suspectId,
    required List<String> clueIds,
  });

  /// Only valid after [accuse].
  Future<CaseReveal> reveal(String caseId);

  Future<DetectiveProfile> profile();

  /// Erases what suspects learned about the player. Case history is kept.
  Future<void> deleteLearningData();
}
