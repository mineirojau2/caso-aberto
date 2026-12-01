package com.casoaberto.engine.orchestrator

import kotlin.test.Test
import kotlin.test.assertEquals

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
    fun decimalsAndEllipsesStayInsideTheSentence() {
        val splitter = SentenceSplitter()
        val sentences = splitter.feed("Custou 3.50 reais... Ninguém sabe. ") + listOfNotNull(splitter.flush())
        assertEquals(listOf("Custou 3.50 reais...", "Ninguém sabe."), sentences)
    }
}
