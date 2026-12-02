package dev.imaginarium.spike.pipeline.orchestration

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class Utf8JoinerTest {
    private val text = "Brasília é ótimo: café."

    @Test
    fun joinsPiecesThatSplitMultibyteCharactersAtAnyByte() {
        val bytes = text.toByteArray(Charsets.UTF_8)
        for (cut in 1 until bytes.size) {
            val joiner = Utf8Joiner()
            val out = StringBuilder()
            listOf(bytes.copyOfRange(0, cut), bytes.copyOfRange(cut, bytes.size)).forEach { piece ->
                joiner.push(piece)?.let { out.append(it) }
            }
            joiner.flush()?.let { out.append(it) }
            assertEquals("cut at byte $cut", text, out.toString())
        }
    }

    @Test
    fun holdsAnIncompleteCharacterUntilItsLastByteArrives() {
        val joiner = Utf8Joiner()
        val accented = "é".toByteArray(Charsets.UTF_8)
        assertNull(joiner.push(accented.copyOfRange(0, 1)))
        assertEquals("é", joiner.push(accented.copyOfRange(1, 2)))
    }

    @Test
    fun flushReturnsWhatWasLeftWaiting() {
        val joiner = Utf8Joiner()
        joiner.push("ç".toByteArray(Charsets.UTF_8).copyOfRange(0, 1))
        assertEquals("�", joiner.flush())
    }
}
