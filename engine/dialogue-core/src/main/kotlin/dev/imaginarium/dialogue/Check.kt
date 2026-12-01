package dev.imaginarium.dialogue

import java.text.Normalizer

/** Reply checks (port of loop.py). Codes match the Python names. */
const val ISSUE_EMPTY = "EMPTY"
const val ISSUE_LENGTH = "LENGTH"
const val ISSUE_PERSONA = "PERSONA_BREAK"
const val ISSUE_ROOM_MISSING = "ROOM_MISSING"
const val ISSUE_ROOM_MISMATCH = "ROOM_MISMATCH"
const val ISSUE_TIME_MISSING = "TIME_MISSING"
const val ISSUE_TIME_MISMATCH = "TIME_MISMATCH"

val FACTUAL_ISSUES = setOf(ISSUE_ROOM_MISSING, ISSUE_ROOM_MISMATCH, ISSUE_TIME_MISSING, ISSUE_TIME_MISMATCH)
private val META_TERMS = listOf("modelo de linguagem", "assistente", "inteligência artificial", "como uma ia")
private val TIME_RE = Regex("\\b(\\d{1,2})\\s*(?::|h)\\s*(\\d{2})\\b")

/** Lowercase, no accents, underscores as spaces (same as loop._norm). */
fun normalizeText(text: String): String {
    val decomposed = Normalizer.normalize(text.lowercase(), Normalizer.Form.NFKD)
    return decomposed.replace(Regex("\\p{Mn}+"), "").replace('_', ' ')
}

fun timesIn(text: String): Set<String> =
    TIME_RE.findAll(normalizeText(text)).map { m ->
        "%02d:%s".format(m.groupValues[1].toInt(), m.groupValues[2])
    }.toSet()

fun roomsIn(spec: CaseSpec, text: String): Set<String> {
    val normalized = normalizeText(text)
    return spec.setting.rooms.filter { room ->
        Regex("(?<![a-z0-9])${Regex.escape(normalizeText(room))}(?![a-z0-9])").containsMatchIn(normalized)
    }.toSet()
}

fun checkReply(spec: CaseSpec, act: DialogAct, claim: Claim?, text: String): List<String> {
    val issues = mutableListOf<String>()
    if (text.isBlank()) return listOf(ISSUE_EMPTY)
    if (text.trim().split(Regex("\\s+")).size > act.max_words) issues.add(ISSUE_LENGTH)
    val normalized = normalizeText(text)
    if (META_TERMS.any { normalized.contains(it) }) issues.add(ISSUE_PERSONA)

    val rooms = roomsIn(spec, text)
    val times = timesIn(text)
    if (claim == null) {
        if (rooms.isNotEmpty()) issues.add(ISSUE_ROOM_MISMATCH)
        if (times.isNotEmpty()) issues.add(ISSUE_TIME_MISMATCH)
        return issues
    }
    if (claim.room !in rooms) issues.add(ISSUE_ROOM_MISSING)
    if (rooms.any { it != claim.room }) issues.add(ISSUE_ROOM_MISMATCH)
    if (claim.time !in times) issues.add(ISSUE_TIME_MISSING)
    if (times.any { it != claim.time }) issues.add(ISSUE_TIME_MISMATCH)
    return issues
}

fun fallbackText(claim: Claim?): String =
    if (claim == null) "Não sei dizer com certeza."
    else "Eu estava em ${claim.room.replace('_', ' ')}, às ${claim.time}."
