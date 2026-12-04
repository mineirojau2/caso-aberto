package dev.imaginarium.game

import android.content.Context
import dev.imaginarium.dialogue.CaseDocument
import dev.imaginarium.dialogue.CaseSession
import dev.imaginarium.dialogue.Mouth
import dev.imaginarium.dialogue.Turn
import dev.imaginarium.dialogue.encodeTurn
import dev.imaginarium.dialogue.world.buildCaseDocument
import dev.imaginarium.dialogue.world.generateVerifiedCase
import dev.imaginarium.game.boca.LlamaMouth
import java.io.File
import java.util.concurrent.Executors
import kotlinx.coroutines.asCoroutineDispatcher
import kotlinx.coroutines.withContext
import kotlin.random.Random

private const val MODEL_FILE = "qwen2.5-0.5b-instruct-q4_k_m.gguf"
// Approximate size of the Q4_K_M file, shown in the status only.
private const val MODEL_SIZE_MB = 398

/** Host side of the Pigeon channel (game/pigeons/engine_api.dart), backed by dialogue-core. */
class NativeGameHost(private val context: Context) : GameHostApi {
    // One thread for every call: model loading and generation are slow, and the case state is not
    // shared between threads.
    private val engineThread = Executors.newSingleThreadExecutor().asCoroutineDispatcher()

    private var mouthLoaded = false
    private var mouth: LlamaMouth? = null
    private var mouthUnavailable: String? = null

    private val cases = LinkedHashMap<String, GameCase>()
    private var currentId: String? = null
    private var nextNumber = 1

    /** One case of the game: the interrogation and what the player decided. */
    private class GameCase(val id: String, val document: CaseDocument, val session: CaseSession) {
        var status: String = "open"
        var accusedSuspect: String? = null
    }

    private fun modelFile(): File {
        val dir = context.getExternalFilesDir(null) ?: context.filesDir
        return File(File(dir, "models"), MODEL_FILE)
    }

    /** Loads the on-phone Boca once. Returns null (and the reason) when the model is not available. */
    private fun loadedMouth(): Mouth? {
        if (!mouthLoaded) {
            mouthLoaded = true
            val file = modelFile()
            if (!file.isFile) {
                mouthUnavailable = "o arquivo do modelo não está no aparelho"
            } else {
                when (val result = LlamaMouth.load(file.absolutePath)) {
                    is LlamaMouth.LoadResult.Loaded -> mouth = result.mouth
                    is LlamaMouth.LoadResult.Unavailable -> mouthUnavailable = result.reason
                }
            }
        }
        return mouth
    }

    private fun game(caseId: String): GameCase =
        cases[caseId] ?: throw IllegalArgumentException("case not found")

    private fun openGame(caseId: String): GameCase {
        val game = game(caseId)
        check(game.status == "open") { "case already closed" }
        return game
    }

    private fun caseMsg(game: GameCase): CaseMsg {
        val spec = game.document.spec
        val session = game.session
        return CaseMsg(
            id = game.id,
            title = "Caso: ${spec.setting.place}",
            what =
                "Caso gerado no aparelho (semente ${spec.seed}). " +
                    "Pergunte a cada suspeito onde ele estava na hora marcada.",
            where = "${spec.setting.place}, ${spec.setting.rooms.size} cômodos",
            suspects =
                session.characters.map {
                    SuspectMsg(id = it.id, name = displayName(it.id), role = it.role, description = it.role)
                },
            transcripts =
                session.characters.associate { character ->
                    character.id to
                        session.turns
                            .filter { it.record.dialogAct.speaker == character.id }
                            .flatMap { lines(it) }
                },
            status = game.status,
        )
    }

    private fun lines(turn: Turn): List<TranscriptLineMsg> =
        listOf(
            TranscriptLineMsg(fromPlayer = true, text = turn.record.playerText, emotion = null),
            suspectLine(turn),
        )

    private fun suspectLine(turn: Turn): TranscriptLineMsg =
        TranscriptLineMsg(
            fromPlayer = false,
            text = turn.record.replyText,
            // A lie never shows its tone: the game must not reveal it (see the case rules).
            emotion = if (turn.record.dialogAct.isLie) "neutral" else turn.record.dialogAct.emotion.label,
        )

    private fun summary(game: GameCase) =
        CaseSummaryMsg(id = game.id, title = caseMsg(game).title, status = game.status)

    override suspend fun engineInfo(): EngineInfoMsg =
        withContext(engineThread) {
            val model = loadedMouth()
            EngineInfoMsg(
                bocaOnDevice = model != null,
                bocaName = model?.name ?: CaseSession.CONTROL_NAME,
            )
        }

    override suspend fun modelStatus(): List<ModelStatusMsg> =
        withContext(engineThread) {
            listOf(ModelStatusMsg(id = "boca", sizeMb = MODEL_SIZE_MB.toLong(), installed = modelFile().isFile))
        }

    override suspend fun listCases(): List<CaseSummaryMsg> =
        withContext(engineThread) { cases.values.reversed().map { summary(it) } }

    override suspend fun currentCase(): CaseSummaryMsg? =
        withContext(engineThread) {
            val game = currentId?.let { cases[it] }
            if (game == null || game.status != "open") null else summary(game)
        }

    override suspend fun startCase(difficulty: String): CaseMsg =
        withContext(engineThread) {
            // Difficulty has no effect yet. Each match gets a new seed, drawn once here and shown
            // in the briefing, so the case can be reproduced with the same seed.
            val id = "caso-${nextNumber++}"
            val seed = Random.nextInt(0, Int.MAX_VALUE)
            val document = buildCaseDocument(generateVerifiedCase(seed))
            val game = GameCase(id, document, CaseSession(document, loadedMouth()))
            cases[id] = game
            currentId = id
            caseMsg(game)
        }

    override suspend fun loadCase(caseId: String): CaseMsg =
        withContext(engineThread) { caseMsg(game(caseId)) }

    override suspend fun ask(caseId: String, suspectId: String, text: String): TranscriptLineMsg =
        withContext(engineThread) {
            // The scripted question for the suspect is played; the typed [text] is not used yet.
            val game = openGame(caseId)
            val turn = game.session.ask(suspectId)
            appendTurnLog(game.id, turn)
            suspectLine(turn)
        }

    private fun appendTurnLog(caseId: String, turn: Turn) {
        // Turn records stay on the phone for debugging (TurnRecord, schema 0.1).
        val dir = File(context.filesDir, "turns").apply { mkdirs() }
        File(dir, "$caseId.jsonl").appendText(encodeTurn(turn.record) + "\n", Charsets.UTF_8)
    }

    override suspend fun accuse(caseId: String, suspectId: String): VerdictMsg =
        withContext(engineThread) {
            val game = openGame(caseId)
            val correct = suspectId == game.session.culpritId
            game.status = if (correct) "solved" else "wrongAccusation"
            game.accusedSuspect = suspectId
            VerdictMsg(correct = correct, status = game.status)
        }

    override suspend fun reveal(caseId: String): RevealMsg =
        withContext(engineThread) {
            val game = game(caseId)
            check(game.accusedSuspect != null) { "reveal before accusation" }
            val session = game.session
            RevealMsg(
                culpritId = session.culpritId,
                solution = "O culpado era ${displayName(session.culpritId)}.",
                // No deduction chain is written for this case yet.
                deductionChain = emptyList(),
                lies =
                    session.lies().map { turn ->
                        LieMsg(
                            suspectId = turn.record.dialogAct.speaker,
                            said = turn.record.replyText,
                            truth = session.factStatement(turn.record.dialogAct.aboutFact).orEmpty(),
                        )
                    },
            )
        }

    override suspend fun profile(): ProfileMsg =
        withContext(engineThread) {
            val all = cases.values
            ProfileMsg(
                casesPlayed = all.size.toLong(),
                casesSolved = all.count { it.status == "solved" }.toLong(),
                accusations = all.count { it.accusedSuspect != null }.toLong(),
                correctAccusations = all.count { it.status == "solved" }.toLong(),
                adaptationSummary = null,
            )
        }

    override suspend fun deleteLearningData() {
        // The native engine keeps no learning data yet (Phase 6 is not in the game), so nothing is erased.
        withContext(engineThread) { }
    }

    /** Frees the on-phone model. Called when the Flutter engine goes away. */
    fun close() {
        mouth?.close()
        mouth = null
    }

    private fun displayName(id: String): String =
        id.replace('_', ' ').split(' ').joinToString(" ") { part -> part.replaceFirstChar { it.uppercase() } }
}
