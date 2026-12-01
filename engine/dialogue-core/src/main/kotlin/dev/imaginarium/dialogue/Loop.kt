package dev.imaginarium.dialogue

import kotlinx.serialization.Serializable

/** Schema 0.1 TurnRecord (schemas/remaining.schema.json). Diagnostics are kept apart. */
@Serializable
data class TurnRecord(
    val schema_version: String = "0.1",
    val turn_id: String,
    val player_text: String,
    val dialog_act: DialogAct,
    val reply_text: String,
    val latency_ms: Map<String, Double>,
)

data class TurnDiagnostics(
    val turnIndex: Int,
    val who: String,
    val act: String,
    val attempts: Int,
    val firstIssues: List<String>,
    val finalIssues: List<String>,
    val fallbackUsed: Boolean,
    val rawOutputs: List<String>,
)

data class Turn(val record: TurnRecord, val diagnostics: TurnDiagnostics)

const val MAX_ATTEMPTS = 3

/**
 * Text loop: Mente (rules) -> fiscal -> Boca -> reply checks, up to [MAX_ATTEMPTS] lines.
 * A null [mouth] is the template-only control (same output as the Python control run).
 */
class DialogueLoop(private val spec: CaseSpec, private val mouth: Mouth?) {

    fun playCase(questions: List<Question>, startIndex: Int = 0): List<Turn> =
        questions.mapIndexed { index, question -> playTurn(question, startIndex + index) }

    private fun playTurn(question: Question, index: Int): Turn {
        val started = System.nanoTime()
        val decision = chooseAct(spec, question)
        check(fiscalAccepts(spec, decision)) { "rules chose a line the fiscal rejects" }
        val act = decision.act
        val claim = decision.claim
        val raw = mutableListOf<String>()
        var firstIssues: List<String> = emptyList()
        var bocaMs = 0.0
        var bocaFirstMs = 0.0
        var attempts = 0
        var fallback = false
        var text: String

        if (mouth == null) {
            text = fallbackText(claim)
            fallback = true
        } else {
            val messages = buildMessages(characterFor(question.who), act, question, MAX_WORDS)
            text = fallbackText(claim)
            fallback = true
            for (attempt in 0 until MAX_ATTEMPTS) {
                attempts++
                val t0 = System.nanoTime()
                val reply = mouth.generate(messages, MAX_NEW_TOKENS).trim()
                val ms = (System.nanoTime() - t0) / 1_000_000.0
                bocaMs += ms
                if (attempt == 0) bocaFirstMs = ms
                raw.add(reply)
                val issues = checkReply(spec, act, claim, reply)
                if (attempt == 0) firstIssues = issues
                if (issues.isEmpty()) {
                    text = reply
                    fallback = false
                    break
                }
            }
        }
        val finalIssues = checkReply(spec, act, claim, text)
        val totalMs = (System.nanoTime() - started) / 1_000_000.0
        val record = TurnRecord(
            turn_id = "case%05d-t%02d".format(spec.seed, index),
            player_text = questionText(question),
            dialog_act = act,
            reply_text = text,
            latency_ms = mapOf("boca" to bocaMs, "boca_first" to bocaFirstMs, "turn" to totalMs),
        )
        val diagnostics = TurnDiagnostics(
            turnIndex = index,
            who = question.who,
            act = act.act,
            attempts = attempts,
            firstIssues = firstIssues,
            finalIssues = finalIssues,
            fallbackUsed = fallback,
            rawOutputs = raw,
        )
        return Turn(record, diagnostics)
    }

    private fun characterFor(id: String): Character =
        spec.characters.firstOrNull { it.id == id } ?: throw IllegalArgumentException("unknown character $id")
}
