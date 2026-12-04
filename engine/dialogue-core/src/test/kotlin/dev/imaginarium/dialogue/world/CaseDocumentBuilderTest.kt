package dev.imaginarium.dialogue.world

import dev.imaginarium.dialogue.CaseDocument
import dev.imaginarium.dialogue.CaseSession
import dev.imaginarium.dialogue.encodeTurn
import dev.imaginarium.dialogue.parseCaseDocument
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class CaseDocumentBuilderTest {
    @Test
    fun sameSeedGivesSameDocument() {
        val first = buildCaseDocument(generateVerifiedCase(3))
        val second = buildCaseDocument(generateVerifiedCase(3))
        assertEquals(first, second)
    }

    @Test
    fun documentHasTheCaseDocumentShape() {
        val spec = generateVerifiedCase(48213)
        val doc = buildCaseDocument(spec)
        assertEquals("0.1", doc.schemaVersion)
        assertEquals(GENERATED_MARKER, doc.marker)
        assertEquals(spec.seed, doc.spec.seed)
        assertEquals(spec.characters.size, doc.questions.size)
        assertEquals(doc.questions.size, doc.controlReplies.size)
        val crimeMinutes = parseTime(spec.timeline.first { it.action.startsWith(CRIME_ACTION_PREFIX) }.t)
        assertTrue(doc.questions.all { it.minutes == crimeMinutes })
        assertEquals(spec.characters.map { it.id }, doc.questions.map { it.who })
    }

    @Test
    fun documentSurvivesJsonRoundTrip() {
        val doc = buildCaseDocument(generateVerifiedCase(7))
        val text = Json.encodeToString(CaseDocument.serializer(), doc)
        assertEquals(doc, parseCaseDocument(text))
    }

    @Test
    fun generatedCaseCanBeInterrogatedToTheEnd() {
        val spec = generateVerifiedCase(11)
        val session = CaseSession(buildCaseDocument(spec), mouth = null)
        assertEquals(spec.culprit, session.culpritId)
        assertEquals("seed%05d".format(spec.seed), session.caseId)
        for (character in session.characters) {
            session.ask(character.id)
        }
        assertEquals(spec.characters.size, session.turns.size)
        session.turns.forEach { encodeTurn(it.record) }
    }

    @Test
    fun verifiedGenerationHoldsForManySeeds() {
        for (seed in 0 until 50) {
            generateVerifiedCase(seed)
        }
    }
}
