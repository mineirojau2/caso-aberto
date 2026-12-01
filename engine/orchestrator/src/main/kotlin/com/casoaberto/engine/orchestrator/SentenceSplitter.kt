package com.casoaberto.engine.orchestrator

import kotlinx.coroutines.flow.Flow

/**
 * Turns a stream of text tokens into sentences so TTS can start on the first one.
 *
 * Rules (pure and deterministic):
 * - A sentence ends at `.`, `!`, `?` or `…` followed by whitespace. Closing quotes and brackets may sit between.
 * - A terminator followed directly by a lowercase letter does not end a sentence (`"Não!" e saiu`).
 * - Portuguese abbreviations such as `Sr.` and `Dra.` do not end a sentence.
 * - A terminator with no whitespace after it yet waits for more text. So does one followed by closing
 *   quotes at the end of the buffer, and an abbreviation. Otherwise whitespace at the end ends the sentence
 *   at once, which keeps first-sentence latency low. Known trade-off: `"Não!" ` followed by a lowercase
 *   token in the next chunk is split; the lowercase rule only applies when the next text is already buffered.
 */
class SentenceSplitter(private val abbreviations: Set<String> = DEFAULT_ABBREVIATIONS) {
    private val buffer = StringBuilder()

    /** Adds a token and returns the sentences it completed, in order. */
    fun feed(token: String): List<String> {
        buffer.append(token)
        val out = ArrayList<String>()
        while (true) {
            val end = findBoundary()
            if (end < 0) break
            val sentence = buffer.substring(0, end).trim()
            buffer.delete(0, end)
            if (sentence.isNotEmpty()) out += sentence
        }
        return out
    }

    /** Returns whatever is left at the end of the stream, or null when nothing is left. */
    fun flush(): String? {
        val rest = buffer.toString().trim()
        buffer.setLength(0)
        return rest.ifEmpty { null }
    }

    /** Index just after the boundary whitespace, or -1 when no complete sentence is buffered. */
    private fun findBoundary(): Int {
        val len = buffer.length
        for (i in 0 until len) {
            if (buffer[i] !in TERMINATORS) continue
            var j = i + 1
            while (j < len && buffer[j] in CLOSERS) j++
            if (j >= len) return -1
            if (!buffer[j].isWhitespace()) continue
            var k = j
            while (k < len && buffer[k].isWhitespace()) k++
            val hasClosers = j > i + 1
            val isAbbreviation = buffer[i] == '.' && isAbbreviation(i)
            if (k >= len) return if (hasClosers || isAbbreviation) -1 else k
            if (buffer[k].isLowerCase()) continue
            if (isAbbreviation) continue
            return k
        }
        return -1
    }

    private fun isAbbreviation(dotIndex: Int): Boolean {
        var start = dotIndex
        while (start > 0 && buffer[start - 1].isLetter()) start--
        val word = buffer.substring(start, dotIndex).lowercase()
        return word in abbreviations
    }

    companion object {
        private val TERMINATORS = setOf('.', '!', '?', '…')
        private val CLOSERS = setOf('"', '”', '»', ')', '\'')
        val DEFAULT_ABBREVIATIONS = setOf(
            "sr", "sra", "srs", "sras", "dr", "dra", "drs", "dras",
            "prof", "profa", "sta", "jr", "av", "tel", "vs", "pe",
        )
    }
}

/** Collects a whole token stream into sentences. Used for speculative (anticipated) responses. */
suspend fun Flow<String>.toSentences(): List<String> {
    val splitter = SentenceSplitter()
    val out = ArrayList<String>()
    collect { token -> out += splitter.feed(token) }
    splitter.flush()?.let { out += it }
    return out
}
