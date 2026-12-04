package dev.imaginarium.dialogue

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class DialogueTest {
    private fun document(): CaseDocument {
        // Case exported by training/caso_training/dialogue/export_case.py (SYNTHETIC, seed 3).
        val file = File("../sample/src/main/assets/dialogue/case_seed3.json")
        return parseCaseDocument(file.readText(Charsets.UTF_8))
    }

    private fun echoMouth() =
        object : Mouth {
            override val name = "echo (tests only)"

            override fun generate(
                messages: List<ChatMessage>,
                maxNewTokens: Int,
            ): String {
                val user = messages.last().content
                val content = user.lines().first { it.startsWith("Conteúdo") }.substringAfter(": ").trimEnd('.')
                return content.replaceFirstChar { it.uppercase() } + "."
            }
        }

    private class FixedMouth(private val reply: String) : Mouth {
        override val name = "fixed (tests only)"

        override fun generate(
            messages: List<ChatMessage>,
            maxNewTokens: Int,
        ): String = reply
    }

    @Test
    fun culpritLieBecomesDenyAndInnocentRevealsTrueRoom() {
        val doc = document()
        val celia = chooseAct(doc.spec, Question("celia", 1210))
        assertEquals("deny", celia.act.act)
        assertTrue(celia.act.isLie)
        assertEquals("biblioteca", celia.claim!!.room)
        val lia = chooseAct(doc.spec, Question("lia", 1210))
        assertEquals("reveal", lia.act.act)
        assertEquals(Claim("lia", "cozinha", "20:10"), lia.claim)
    }

    @Test
    fun everyRuleDecisionIsAcceptedByTheFiscal() {
        val doc = document()
        for (question in doc.questions) {
            assertTrue(fiscalAccepts(doc.spec, chooseAct(doc.spec, question)))
        }
    }

    @Test
    fun replyChecksCatchRoomTimePersonaAndLength() {
        val doc = document()
        val reveal = chooseAct(doc.spec, Question("lia", 1210)).act
        val claim = Claim("lia", "cozinha", "20:10")
        assertEquals(emptyList<String>(), checkReply(doc.spec, reveal, claim, "Eu estava na cozinha, às 20:10."))
        assertTrue(checkReply(doc.spec, reveal, claim, "Eu estava no hall, às 20:10.").contains(ISSUE_ROOM_MISMATCH))
        assertTrue(checkReply(doc.spec, reveal, claim, "Eu estava na cozinha, às 21:00.").contains(ISSUE_TIME_MISMATCH))
        assertTrue(checkReply(doc.spec, reveal, claim, "Eu estava na cozinha.").contains(ISSUE_TIME_MISSING))
        assertTrue(checkReply(doc.spec, reveal, claim, "Como uma IA, cozinha, 20:10.").contains(ISSUE_PERSONA))
        assertTrue(checkReply(doc.spec, reveal, claim, List(31) { "palavra" }.joinToString(" ")).contains(ISSUE_LENGTH))
    }

    @Test
    fun templateControlMatchesThePythonControlReplies() {
        // Parity check: the Kotlin loop without a model reproduces the Python control output.
        val doc = document()
        val turns = DialogueLoop(doc.spec, null).playCase(doc.questions)
        assertEquals(doc.controlReplies, turns.map { it.record.replyText })
    }

    @Test
    fun badMouthEndsInTemplateAfterThreeAttempts() {
        val doc = document()
        val turns = DialogueLoop(doc.spec, FixedMouth("Estava na cozinha.")).playCase(doc.questions)
        for (turn in turns) {
            assertEquals(MAX_ATTEMPTS, turn.diagnostics.attempts)
            assertTrue(turn.diagnostics.fallbackUsed)
            assertTrue(turn.diagnostics.finalIssues.isEmpty())
        }
    }

    @Test
    fun goodMouthNeedsNoFallback() {
        val doc = document()
        val turns = DialogueLoop(doc.spec, echoMouth()).playCase(doc.questions)
        assertFalse(turns.any { it.diagnostics.fallbackUsed })
        assertTrue(turns.all { it.diagnostics.attempts == 1 })
    }

    @Test
    fun turnRecordSerializesToSchemaFields() {
        val doc = document()
        val turn = DialogueLoop(doc.spec, null).playCase(doc.questions).first()
        val text = encodeTurn(turn.record)
        assertTrue(text.contains("\"turn_id\""))
        assertTrue(text.contains("\"latency_ms\""))
    }

    @Test
    fun promptDoesNotLeakTheSecret() {
        val doc = document()
        val celia = doc.spec.characters.first { it.id == "celia" }
        val question = Question("celia", 1210)
        val messages = buildMessages(celia, chooseAct(doc.spec, question).act, questionText(question), MAX_WORDS)
        val joined = messages.joinToString(" ") { it.content }
        assertFalse(joined.contains(celia.secret ?: ""))
    }
}
