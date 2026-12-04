package dev.imaginarium.dialogue

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class CaseSessionTest {
    private fun document(): CaseDocument {
        // Same generated case as DialogueTest (seed 3).
        val file = File("../sample/src/main/assets/dialogue/case_seed3.json")
        return parseCaseDocument(file.readText(Charsets.UTF_8))
    }

    @Test
    fun asksEachSuspectOnceInScriptOrderWithControlReplies() {
        val doc = document()
        val session = CaseSession(doc, mouth = null)
        assertEquals("seed00003", session.caseId)
        assertEquals(CaseSession.CONTROL_NAME, session.mouthName)

        for (character in session.characters) {
            session.ask(character.id)
        }
        assertEquals(doc.questions.size, session.turns.size)
        assertEquals(doc.controlReplies, session.turns.map { it.record.replyText })
        for (character in session.characters) {
            assertNull(session.nextQuestionIndex(character.id))
        }
    }

    @Test(expected = IllegalStateException::class)
    fun askingTwiceWithoutQuestionsThrows() {
        val session = CaseSession(document(), mouth = null)
        val who = session.characters.first().id
        session.ask(who)
        session.ask(who)
    }

    @Test
    fun liesAreRecordedAndCarryTheirFactStatement() {
        val doc = document()
        val session = CaseSession(doc, mouth = null)
        for (character in session.characters) {
            session.ask(character.id)
        }
        val lies = session.lies()
        assertEquals(doc.spec.plannedLies.size, lies.size)
        for (turn in lies) {
            assertTrue(turn.record.dialogAct.isLie)
            assertTrue(session.factStatement(turn.record.dialogAct.aboutFact) != null)
        }
    }

    @Test
    fun unknownFactHasNoStatement() {
        val session = CaseSession(document(), mouth = null)
        assertNull(session.factStatement("f_does_not_exist"))
        assertFalse(session.characters.isEmpty())
    }
}
