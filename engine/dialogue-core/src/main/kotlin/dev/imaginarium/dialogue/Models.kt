package dev.imaginarium.dialogue

import kotlinx.serialization.Serializable

/** Case document exported by training/caso_training/dialogue/export_case.py (SAMPLE). */
@Serializable
data class CaseDocument(
    val schema_version: String,
    val marker: String,
    val spec: CaseSpec,
    val questions: List<Question>,
    val control_replies: List<String>,
)

@Serializable
data class CaseSpec(
    val seed: Int,
    val setting: Setting,
    val culprit: String,
    val characters: List<Character>,
    val timeline: List<Event>,
    val facts: List<Fact>,
    val planned_lies: List<PlannedLie>,
)

@Serializable
data class Setting(val place: String, val rooms: List<String>)

@Serializable
data class Character(val id: String, val role: String, val secret: String? = null, val motive: String? = null)

@Serializable
data class Event(val t: String, val who: String, val where: String, val action: String)

@Serializable
data class Fact(val id: String, val statement: String, val known_by: List<String>)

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
    val schema_version: String = "0.1",
    val speaker: String,
    val act: String,
    val about_fact: String?,
    val content: String,
    val is_lie: Boolean,
    val emotion: Emotion,
    val style_hints: List<String> = emptyList(),
    val max_words: Int,
)

@Serializable
data class Emotion(val label: String, val intensity: Double)
