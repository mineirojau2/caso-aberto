package dev.imaginarium.dialogue

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

/** Schema 0.1 TurnRecord (schemas/remaining.schema.json). Diagnostics are kept apart. */
@Serializable
data class TurnRecord(
    @SerialName("schema_version") val schemaVersion: String = "0.1",
    @SerialName("turn_id") val turnId: String,
    @SerialName("player_text") val playerText: String,
    @SerialName("dialog_act") val dialogAct: DialogAct,
    @SerialName("reply_text") val replyText: String,
    @SerialName("latency_ms") val latencyMs: Map<String, Double>,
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
private const val NANOS_PER_MILLI = 1_000_000.0

private class BocaTiming(val total: Double, val first: Double)

/** Result of the generation attempts for one turn. */
private class Generation(
    val text: String,
    val fallback: Boolean,
    val attempts: Int,
    val raw: List<String>,
    val firstIssues: List<String>,
    val timing: BocaTiming,
)

/** What one turn is about: who answers, what the player did, and the prompt for the Boca. */
private class TurnRequest(val who: String, val playerText: String, val prompt: String, val decision: Decision)

private class Attempt(val text: String, val issues: List<String>, val ms: Double)

/**
 * Text loop: Mente (rules) -> fiscal -> Boca -> reply checks, up to [MAX_ATTEMPTS] lines.
 * A null [mouth] is the template-only control (same output as the Python control run).
 */
class DialogueLoop(private val spec: CaseSpec, private val mouth: Mouth?) {
    fun playCase(
        questions: List<Question>,
        startIndex: Int = 0,
    ): List<Turn> = questions.mapIndexed { index, question -> playTurn(question, startIndex + index) }

    /** One question: the rules pick the act, the fiscal checks it, then the reply is generated. */
    private fun playTurn(
        question: Question,
        index: Int,
    ): Turn {
        val started = System.nanoTime()
        val decision = chooseAct(spec, question)
        check(fiscalAccepts(spec, decision)) { "rules chose a line the fiscal rejects" }
        val request = TurnRequest(question.who, questionText(question), questionText(question), decision)
        return finishTurn(started, request, index)
    }

    /**
     * One confrontation: the player shows [clue]. The rules pick the act (see [confrontDecision]),
     * then the same fiscal and reply checks as a question.
     */
    fun playConfrontation(
        who: String,
        clue: Clue,
        exposedLies: Set<String>,
        index: Int,
    ): Turn {
        val started = System.nanoTime()
        val decision = confrontDecision(spec, who, clue, exposedLies)
        check(fiscalAccepts(spec, decision)) { "rules chose a line the fiscal rejects" }
        val prompt = "O detetive mostra uma pista encontrada em ${clue.where.replace('_', ' ')}."
        return finishTurn(started, TurnRequest(who, "Mostro a pista: ${clue.id}", prompt, decision), index)
    }

    private fun finishTurn(
        started: Long,
        request: TurnRequest,
        index: Int,
    ): Turn {
        val decision = request.decision
        val generation = generate(request.who, request.prompt, decision)
        val finalIssues = checkReply(spec, decision.act, decision.claim, generation.text)
        val record =
            TurnRecord(
                turnId = "case%05d-t%02d".format(spec.seed, index),
                playerText = request.playerText,
                dialogAct = decision.act,
                replyText = generation.text,
                latencyMs =
                    mapOf(
                        "boca" to generation.timing.total,
                        "boca_first" to generation.timing.first,
                        "turn" to elapsedMs(started),
                    ),
            )
        val diagnostics =
            TurnDiagnostics(
                turnIndex = index,
                who = request.who,
                act = decision.act.act,
                attempts = generation.attempts,
                firstIssues = generation.firstIssues,
                finalIssues = finalIssues,
                fallbackUsed = generation.fallback,
                rawOutputs = generation.raw,
            )
        return Turn(record, diagnostics)
    }

    private fun generate(
        who: String,
        prompt: String,
        decision: Decision,
    ): Generation {
        val fallback = fallbackText(decision.claim)
        val model = mouth ?: return Generation(fallback, true, 0, emptyList(), emptyList(), BocaTiming(0.0, 0.0))
        val messages = buildMessages(characterFor(who), decision.act, prompt, MAX_WORDS)
        val attempts = mutableListOf<Attempt>()
        while (attempts.size < MAX_ATTEMPTS && attempts.none { it.issues.isEmpty() }) {
            attempts.add(runAttempt(model, messages, decision))
        }
        val accepted = attempts.firstOrNull { it.issues.isEmpty() }
        return Generation(
            text = accepted?.text ?: fallback,
            fallback = accepted == null,
            attempts = attempts.size,
            raw = attempts.map { it.text },
            firstIssues = attempts.firstOrNull()?.issues ?: emptyList(),
            timing = BocaTiming(attempts.sumOf { it.ms }, attempts.firstOrNull()?.ms ?: 0.0),
        )
    }

    private fun runAttempt(
        model: Mouth,
        messages: List<ChatMessage>,
        decision: Decision,
    ): Attempt {
        val t0 = System.nanoTime()
        val reply = model.generate(messages, MAX_NEW_TOKENS).trim()
        val ms = elapsedMs(t0)
        return Attempt(reply, checkReply(spec, decision.act, decision.claim, reply), ms)
    }

    private fun elapsedMs(startNanos: Long): Double = (System.nanoTime() - startNanos) / NANOS_PER_MILLI

    private fun characterFor(id: String): Character =
        spec.characters.firstOrNull { it.id == id } ?: throw IllegalArgumentException("unknown character $id")
}
