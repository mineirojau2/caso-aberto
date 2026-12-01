package dev.imaginarium.dialogue

/** Rule-based Mente (port of policy_rules.py). Only the case decides what is said. */
const val MAX_WORDS = 30

fun questionText(question: Question): String = "Onde você estava às ${formatTime(question.minutes)}?"

fun alternativeRoom(spec: CaseSpec, room: String): String =
    spec.setting.rooms.firstOrNull { it != room } ?: throw IllegalArgumentException("need two rooms")

private fun act(
    speaker: String,
    kind: String,
    about: String?,
    content: String,
    isLie: Boolean,
    label: String,
    intensity: Double,
) = DialogAct(
    speaker = speaker,
    act = kind,
    about_fact = about,
    content = content,
    is_lie = isLie,
    emotion = Emotion(label, intensity),
    max_words = MAX_WORDS,
)

fun chooseAct(spec: CaseSpec, question: Question): Decision {
    val who = question.who
    val minutes = question.minutes
    val room = presence(spec, who, minutes)
    val deflect = Decision(
        act(who, "deflect", null, "Não me lembro bem disso.", false, "neutral", 0.3),
        null,
    )
    if (room == null) return deflect
    val factId = presenceFactId(who, room, minutes)
    val fact = spec.facts.firstOrNull { it.id == factId } ?: return deflect
    val timeText = formatTime(minutes)
    val planned = spec.planned_lies.any { it.by == who && it.about == factId }
    if (planned) {
        val lieRoom = alternativeRoom(spec, room)
        val content = "estava em ${lieRoom.replace('_', ' ')} às $timeText"
        return Decision(
            act(who, "deny", factId, content, true, "nervous", 0.6),
            Claim(who, lieRoom, timeText),
        )
    }
    if (who in fact.known_by) {
        val content = "estava em ${room.replace('_', ' ')} às $timeText"
        return Decision(
            act(who, "reveal", factId, content, false, "calm", 0.2),
            Claim(who, room, timeText),
        )
    }
    return Decision(
        act(who, "deflect", factId, "Não sei dizer com certeza.", false, "neutral", 0.3),
        null,
    )
}

/** The fiscal checks for the claims the rules produce (port of Fiscal.check_act, same subset). */
fun fiscalAccepts(spec: CaseSpec, decision: Decision): Boolean {
    val act = decision.act
    val claim = decision.claim ?: return !act.is_lie
    val factId = act.about_fact ?: return false
    val fact = spec.facts.firstOrNull { it.id == factId } ?: return false
    val value = presence(spec, claim.who, parseTime(claim.time)) == claim.room
    if (act.is_lie) {
        return !value && spec.planned_lies.any { it.by == act.speaker && it.about == factId }
    }
    return value && act.speaker in fact.known_by
}
