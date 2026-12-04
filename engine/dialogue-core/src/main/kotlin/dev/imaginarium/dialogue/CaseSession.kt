package dev.imaginarium.dialogue

/**
 * One interrogation of one case, as the game sees it (Phase 9 bridge).
 *
 * The case document scripts one question per suspect in its order. [ask] plays the next
 * unanswered question for that suspect through [DialogueLoop]; the typed text of the player is
 * not used yet (the text Mente and Boca need is the scripted question). A null [mouth] gives the
 * template control replies, and [mouthName] says which one is in use.
 */
class CaseSession(
    private val document: CaseDocument,
    private val mouth: Mouth?,
) {
    private val spec: CaseSpec = document.spec
    private val questions: List<Question> = document.questions.map { Question(it.who, it.minutes) }
    private val loop = DialogueLoop(spec, mouth)
    private val answered = mutableSetOf<Int>()
    private val _turns = mutableListOf<Turn>()
    private val clueById: Map<String, Clue> = spec.clues.associateBy { it.id }
    private val found = LinkedHashSet<String>(clueIdsInCrimeRoom(spec))
    private val exposedLies = mutableSetOf<String>()

    /** Stable id of this case for the game: the seed of the case document. */
    val caseId: String = "seed%05d".format(spec.seed)

    val mouthName: String = mouth?.name ?: CONTROL_NAME

    val culpritId: String get() = spec.culprit

    val characters: List<Character> get() = spec.characters

    val turns: List<Turn> get() = _turns.toList()

    /** Clues the player has found, in the order they were found. */
    val foundClueIds: List<String> get() = found.toList()

    /** Index into the scripted questions of the next unanswered question for [who], or null. */
    fun nextQuestionIndex(who: String): Int? {
        return questions.indices.firstOrNull { it !in answered && questions[it].who == who }
    }

    /** Plays the next scripted question for [who] and records the turn. */
    fun ask(who: String): Turn {
        val index = checkNotNull(nextQuestionIndex(who)) { "no question left for $who" }
        val turn = loop.playCase(listOf(questions[index]), startIndex = index).single()
        answered += index
        _turns += turn
        discoverFrom(turn)
        return turn
    }

    /**
     * Shows a found clue to [who] and records the turn. A clue that proves a lie makes the suspect
     * concede the true version once; the clue must be found first.
     */
    fun confront(
        who: String,
        clueId: String,
    ): Turn {
        val clue = requireNotNull(clueById[clueId]) { "unknown clue $clueId" }
        require(clueId in found) { "clue $clueId is not found yet" }
        require(spec.characters.any { it.id == who }) { "unknown character $who" }
        val turn = loop.playConfrontation(who, clue, exposedLies.toSet(), _turns.size)
        val act = turn.record.dialogAct
        if (act.act == "concede") act.aboutFact?.let { exposedLies += it }
        _turns += turn
        return turn
    }

    /** A truthful reveal of a fact proves the clues that support it. */
    private fun discoverFrom(turn: Turn) {
        val act = turn.record.dialogAct
        if (act.act != "reveal") return
        val fact = act.aboutFact ?: return
        spec.clues.filter { fact in it.supports }.forEach { found += it.id }
    }

    /** Turns where the suspect lied, in the order they were asked. */
    fun lies(): List<Turn> = _turns.filter { it.record.dialogAct.isLie }

    /** Fact text for a fact id of the case, or null when the id is unknown. */
    fun factStatement(factId: String?): String? = spec.facts.firstOrNull { it.id == factId }?.statement

    companion object {
        const val CONTROL_NAME = "modo controle (sem modelo de linguagem)"
    }
}
