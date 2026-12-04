package dev.imaginarium.dialogue

/** Rule-based Mente (port of policy_rules.py). Only the case decides what is said. */
const val MAX_WORDS = 30

private const val DEFLECT_TEXT = "Não me lembro bem disso."
private const val UNSURE_TEXT = "Não sei dizer com certeza."
private const val INTENSITY_LOW = 0.3
private const val INTENSITY_CALM = 0.2
private const val INTENSITY_NERVOUS = 0.6

fun questionText(question: Question): String = "Onde você estava às ${formatTime(question.minutes)}?"

fun alternativeRoom(
    spec: CaseSpec,
    room: String,
): String = spec.setting.rooms.firstOrNull { it != room } ?: throw IllegalArgumentException("need two rooms")

internal fun act(
    speaker: String,
    kind: String,
    aboutFact: String?,
    content: String,
    emotion: Emotion,
): DialogAct =
    DialogAct(
        speaker = speaker,
        act = kind,
        aboutFact = aboutFact,
        content = content,
        isLie = false,
        emotion = emotion,
        maxWords = MAX_WORDS,
    )

private fun deflect(
    who: String,
    aboutFact: String?,
    content: String,
): Decision = Decision(act(who, "deflect", aboutFact, content, Emotion("neutral", INTENSITY_LOW)), null)

/** The Mente rules for one question: deny a planned lie, reveal what the character knows, else deflect. */
fun chooseAct(
    spec: CaseSpec,
    question: Question,
): Decision {
    val who = question.who
    val minutes = question.minutes
    val room = presence(spec, who, minutes)
    val factId = room?.let { presenceFactId(who, it, minutes) }
    val fact = spec.facts.firstOrNull { it.id == factId }
    val timeText = formatTime(minutes)
    return when {
        room == null || factId == null || fact == null -> deflect(who, null, DEFLECT_TEXT)
        spec.plannedLies.any { it.by == who && it.about == factId } -> {
            val lieRoom = alternativeRoom(spec, room)
            Decision(
                act(
                    who,
                    "deny",
                    factId,
                    "estava em ${lieRoom.replace('_', ' ')} às $timeText",
                    Emotion("nervous", INTENSITY_NERVOUS),
                ).copy(isLie = true),
                Claim(who, lieRoom, timeText),
            )
        }
        who in fact.knownBy ->
            Decision(
                act(
                    who,
                    "reveal",
                    factId,
                    "estava em ${room.replace('_', ' ')} às $timeText",
                    Emotion("calm", INTENSITY_CALM),
                ),
                Claim(who, room, timeText),
            )
        else -> deflect(who, factId, UNSURE_TEXT)
    }
}

/** The fiscal checks for the claims the rules produce (port of Fiscal.check_act, same subset). */
fun fiscalAccepts(
    spec: CaseSpec,
    decision: Decision,
): Boolean {
    val act = decision.act
    val claim = decision.claim
    val factId = act.aboutFact
    val fact = spec.facts.firstOrNull { it.id == factId }
    val value = claim?.let { presence(spec, it.who, parseTime(it.time)) == it.room }
    return when {
        claim == null -> !act.isLie
        factId == null || fact == null -> false
        act.isLie -> value == false && spec.plannedLies.any { it.by == act.speaker && it.about == factId }
        else -> value == true && act.speaker in fact.knownBy
    }
}
