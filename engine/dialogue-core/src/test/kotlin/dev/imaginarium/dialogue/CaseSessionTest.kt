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

    @Test
    fun crimeRoomCluesAreFoundFromTheStart() {
        val session = CaseSession(document(), mouth = null)
        assertEquals(listOf("clue:scene", "clue:trace"), session.foundClueIds)
    }

    @Test
    fun trueRevealFindsTheAlibiClue() {
        val session = CaseSession(document(), mouth = null)
        session.ask("lia")
        assertTrue("clue:alibi:lia" in session.foundClueIds)
        assertFalse("clue:alibi:tito" in session.foundClueIds)
    }

    @Test(expected = IllegalArgumentException::class)
    fun confrontingWithAClueNotFoundYetThrows() {
        CaseSession(document(), mouth = null).confront("celia", "clue:alibi:lia")
    }

    @Test
    fun clueThatProvesALieMakesTheCulpritConcedeOnce() {
        val session = CaseSession(document(), mouth = null)
        val first = session.confront("celia", "clue:trace")
        val act = first.record.dialogAct
        assertEquals("concede", act.act)
        assertFalse(act.isLie)
        assertEquals("at:celia:escritorio@20:10", act.aboutFact)
        assertEquals("Eu estava em escritorio, às 20:10.", first.record.replyText)

        val second = session.confront("celia", "clue:trace")
        assertEquals("deflect", second.record.dialogAct.act)
        assertTrue(session.lies().isEmpty())
    }

    @Test
    fun clueThatDoesNotContradictLeavesTheSuspectUnmoved() {
        val session = CaseSession(document(), mouth = null)
        val turn = session.confront("lia", "clue:scene")
        assertEquals("deflect", turn.record.dialogAct.act)
        assertEquals(null, turn.record.dialogAct.aboutFact)
    }
}
