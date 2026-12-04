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

    /** Stable id of this case for the game: the seed of the case document. */
    val caseId: String = "seed%05d".format(spec.seed)

    val mouthName: String = mouth?.name ?: CONTROL_NAME

    val culpritId: String get() = spec.culprit

    val characters: List<Character> get() = spec.characters

    val turns: List<Turn> get() = _turns.toList()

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
        return turn
    }

    /** Turns where the suspect lied, in the order they were asked. */
    fun lies(): List<Turn> = _turns.filter { it.record.dialogAct.isLie }

    /** Fact text for a fact id of the case, or null when the id is unknown. */
    fun factStatement(factId: String?): String? = spec.facts.firstOrNull { it.id == factId }?.statement

    companion object {
        const val CONTROL_NAME = "modo controle (sem modelo de linguagem)"
    }
}
