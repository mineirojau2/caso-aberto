package dev.imaginarium.dialogue

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

/** Case document exported by training/caso_training/dialogue/export_case.py (marker SYNTHETIC). */
@Serializable
data class CaseDocument(
    @SerialName("schema_version") val schemaVersion: String,
    val marker: String,
    val spec: CaseSpec,
    val questions: List<Question>,
    @SerialName("control_replies") val controlReplies: List<String>,
)

@Serializable
data class CaseSpec(
    val seed: Int,
    val setting: Setting,
    val culprit: String,
    val characters: List<Character>,
    val timeline: List<Event>,
    val facts: List<Fact>,
    @SerialName("planned_lies") val plannedLies: List<PlannedLie>,
    val clues: List<Clue> = emptyList(),
)

@Serializable
data class Setting(val place: String, val rooms: List<String>)

@Serializable
data class Character(val id: String, val role: String, val secret: String? = null, val motive: String? = null)

@Serializable
data class Event(val t: String, val who: String, val where: String, val action: String)

@Serializable
data class Fact(
    val id: String,
    val statement: String,
    @SerialName("known_by") val knownBy: List<String>,
)

/** A clue the player can find in [where] and show to suspects. [supports] lists the fact ids it proves. */
@Serializable
data class Clue(val id: String, val where: String, val supports: List<String>)

@Serializable
data class PlannedLie(val by: String, val about: String, val reason: String)

@Serializable
data class Question(val who: String, val minutes: Int)

/** A checkable statement: a person was in a room at a time ("HH:MM"). */
data class Claim(val who: String, val room: String, val time: String)

/** What the Mente decided for one question. [claim] is null for deflect. */
data class Decision(val act: DialogAct, val claim: Claim?)

@Serializable
data class DialogAct(
    @SerialName("schema_version") val schemaVersion: String = "0.1",
    val speaker: String,
    val act: String,
    @SerialName("about_fact") val aboutFact: String?,
    val content: String,
    @SerialName("is_lie") val isLie: Boolean,
    val emotion: Emotion,
    @SerialName("style_hints") val styleHints: List<String> = emptyList(),
    @SerialName("max_words") val maxWords: Int,
)

@Serializable
data class Emotion(val label: String, val intensity: Double)
