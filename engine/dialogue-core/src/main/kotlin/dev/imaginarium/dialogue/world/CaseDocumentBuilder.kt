package dev.imaginarium.dialogue.world

import dev.imaginarium.dialogue.CaseDocument
import dev.imaginarium.dialogue.CaseSpec
import dev.imaginarium.dialogue.Character
import dev.imaginarium.dialogue.DialogueLoop
import dev.imaginarium.dialogue.Event
import dev.imaginarium.dialogue.Fact
import dev.imaginarium.dialogue.PlannedLie
import dev.imaginarium.dialogue.Question
import dev.imaginarium.dialogue.Setting

// Builds the CaseDocument the game reads, from a case generated on the phone. Port of
// training/caso_training/dialogue/export_case.py and policy_rules.suspect_questions.

/** Marker for a case generated on the device from a seed. It is not SAMPLE or SYNTHETIC data. */
const val GENERATED_MARKER = "GENERATED"

/** Generates a case from [seed] and refuses it unless the verifier accepts it. */
fun generateVerifiedCase(seed: Int): WorldSpec {
    val spec = generateCase(seed)
    val result = verifyCase(spec)
    check(result.ok) { "seed $seed does not pass the verifier: ${result.codes}" }
    return spec
}

/** One question per suspect, all about the crime time, in character order (fixed script). */
fun suspectQuestions(spec: WorldSpec): List<Question> {
    val crime =
        requireNotNull(spec.timeline.firstOrNull { it.action.startsWith(CRIME_ACTION_PREFIX) }) {
            "case has no crime event"
        }
    val minutes = parseTime(crime.t)
    return spec.characters.map { Question(it.id, minutes) }
}

/** The game's view of a generated case: the same data, in the dialogue-core model. */
fun toCaseSpec(spec: WorldSpec): CaseSpec =
    CaseSpec(
        seed = spec.seed,
        setting = Setting(place = spec.setting.place, rooms = spec.setting.rooms),
        culprit = spec.culprit,
        characters = spec.characters.map { Character(it.id, it.role, it.secret, it.motive) },
        timeline = spec.timeline.map { Event(it.t, it.who, it.where, it.action) },
        facts = spec.facts.map { Fact(it.id, it.statement, it.knownBy) },
        plannedLies = spec.plannedLies.map { PlannedLie(it.by, it.about, it.reason) },
    )

/**
 * CaseDocument 0.1 for [spec]. The control replies are the template run (no model), so the
 * document is the same on every phone for the same seed.
 */
fun buildCaseDocument(spec: WorldSpec): CaseDocument {
    val caseSpec = toCaseSpec(spec)
    val questions = suspectQuestions(spec)
    val replies = DialogueLoop(caseSpec, null).playCase(questions).map { it.record.replyText }
    return CaseDocument(
        schemaVersion = SCHEMA_VERSION,
        marker = GENERATED_MARKER,
        spec = caseSpec,
        questions = questions,
        controlReplies = replies,
    )
}
