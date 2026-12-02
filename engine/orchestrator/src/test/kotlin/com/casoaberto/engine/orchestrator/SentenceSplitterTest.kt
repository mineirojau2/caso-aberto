package com.casoaberto.engine.orchestrator

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue

class SentenceSplitterTest {
    private val text = "Sr. Silva chegou. Ela disse: \"Não!\" e saiu. Fim"

    @Test
    fun splitsOnTerminatorsButNotOnAbbreviationsOrLowercaseContinuations() {
        val splitter = SentenceSplitter()
        val sentences = splitter.feed(text) + listOfNotNull(splitter.flush())
        assertEquals(
            listOf("Sr. Silva chegou.", "Ela disse: \"Não!\" e saiu.", "Fim"),
            sentences,
        )
    }

    @Test
    fun streamingOneCharacterAtATimeGivesTheSameSentences() {
        val splitter = SentenceSplitter()
        val sentences = text.map { splitter.feed(it.toString()) }.flatten() + listOfNotNull(splitter.flush())
        assertEquals(
            listOf("Sr. Silva chegou.", "Ela disse: \"Não!\" e saiu.", "Fim"),
            sentences,
        )
    }

    @Test
    fun firstSentenceIsEmittedBeforeTheLastTokenOfTheStream() {
        val tokens = listOf("Sim", ",", " ouvi", " o", " barulho.", " Depois", " saí", " da", " cozinha", ".")
        val splitter = SentenceSplitter()
        val emittedAt = mutableListOf<Int>()
        tokens.forEachIndexed { index, token -> splitter.feed(token).forEach { _ -> emittedAt += index } }
        assertEquals(listOf(5), emittedAt, "the first sentence completes when the whitespace after it arrives")
        assertTrue(emittedAt.first() < tokens.lastIndex, "the first sentence should not wait for the last token")
    }

    @Test
    fun decimalsAndEllipsesStayInsideTheSentence() {
        val splitter = SentenceSplitter()
        val sentences = splitter.feed("Custou 3.50 reais... Ninguém sabe. ") + listOfNotNull(splitter.flush())
        assertEquals(listOf("Custou 3.50 reais...", "Ninguém sabe."), sentences)
    }
}
