package dev.imaginarium.dialogue

private const val INTENSITY_LOW = 0.3
private const val INTENSITY_CONCEDE = 0.7
private const val UNMOVED_TEXT = "Isso não muda o que eu disse."
private val PRESENCE_ID_RE = Regex("^at:([^:]+):([^@]+)@(\\d{2}:\\d{2})$")

/** Clues the player can use at the start: the ones found in the room where the crime happened. */
fun clueIdsInCrimeRoom(spec: CaseSpec): List<String> {
    val room = crimeRoom(spec)
    return spec.clues.filter { it.where == room }.map { it.id }
}

/** Claim for a presence fact id ("at:who:room@HH:MM"), or null for any other fact. */
fun presenceClaim(factId: String): Claim? {
    val match = PRESENCE_ID_RE.find(factId) ?: return null
    val (who, room, time) = match.destructured
    return Claim(who, room, time)
}

/**
 * Rules for showing [clue] to [who]. If the clue proves a presence the suspect lied about (and
 * that lie is not exposed yet), the suspect concedes the true version. Otherwise the suspect
 * stands by the statement. Only the case decides what is said, as in [chooseAct].
 */
fun confrontDecision(
    spec: CaseSpec,
    who: String,
    clue: Clue,
    exposedLies: Set<String>,
): Decision {
    val lieFact =
        clue.supports.firstOrNull { fact ->
            fact !in exposedLies && spec.plannedLies.any { it.by == who && it.about == fact }
        }
    val truth = lieFact?.let { presenceClaim(it) }
    if (lieFact == null || truth == null || truth.who != who) {
        return Decision(
            act(who, "deflect", null, UNMOVED_TEXT, Emotion("neutral", INTENSITY_LOW)),
            null,
        )
    }
    val claim = Claim(who, truth.room, truth.time)
    val reply = "Eu estava em ${claim.room.replace('_', ' ')}, às ${claim.time}."
    return Decision(
        act(who, "concede", lieFact, reply, Emotion("nervous", INTENSITY_CONCEDE)).copy(isLie = false),
        claim,
    )
}
