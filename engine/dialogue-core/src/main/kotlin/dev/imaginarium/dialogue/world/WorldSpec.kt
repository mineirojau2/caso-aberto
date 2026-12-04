package dev.imaginarium.dialogue.world

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

/**
 * CaseSpec 0.1 as the Python generator writes it (training/caso_training/world/generator.py).
 * The field names are the JSON names, so the output can be compared with the Python fixtures.
 */
@Serializable
data class WorldSpec(
    @SerialName("schema_version") val schemaVersion: String,
    val seed: Int,
    val template: String,
    val setting: WorldSetting,
    @SerialName("victim_or_target") val victimOrTarget: WorldTarget,
    val culprit: String,
    val characters: List<WorldCharacter>,
    val timeline: List<WorldEvent>,
    val facts: List<WorldFact>,
    @SerialName("planned_lies") val plannedLies: List<WorldLie>,
    val clues: List<WorldClue>,
    @SerialName("solution_path") val solutionPath: List<String>,
)

@Serializable
data class WorldSetting(
    val place: String,
    val era: String,
    val rooms: List<String>,
)

@Serializable
data class WorldTarget(
    val type: String,
    val name: String,
    val owner: String,
)

@Serializable
data class WorldCharacter(
    val id: String,
    val role: String,
    val secret: String? = null,
    val motive: String? = null,
)

@Serializable
data class WorldEvent(
    val t: String,
    val who: String,
    val where: String,
    val action: String,
)

@Serializable
data class WorldFact(
    val id: String,
    val statement: String,
    @SerialName("known_by") val knownBy: List<String>,
    @SerialName("discoverable_via") val discoverableVia: List<String>,
)

@Serializable
data class WorldLie(
    val by: String,
    val about: String,
    val reason: String,
)

@Serializable
data class WorldClue(
    val id: String,
    val where: String,
    val supports: List<String>,
)
