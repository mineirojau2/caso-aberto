package dev.imaginarium.spike.pipeline.orchestration

import java.io.ByteArrayOutputStream

/**
 * Joins raw token pieces into text. A token can end in the middle of a multibyte UTF-8 character, so
 * incomplete trailing bytes wait for the next piece.
 */
internal class Utf8Joiner {
    private val pending = ByteArrayOutputStream()

    /** Text that is complete so far, or null when every byte is still waiting for its character. */
    fun push(piece: ByteArray): String? {
        pending.write(piece)
        val bytes = pending.toByteArray()
        val cut = completeLength(bytes)
        if (cut == 0) return null
        pending.reset()
        pending.write(bytes, cut, bytes.size - cut)
        return String(bytes, 0, cut, Charsets.UTF_8)
    }

    /** Whatever is left at the end of the reply. */
    fun flush(): String? {
        if (pending.size() == 0) return null
        val rest = String(pending.toByteArray(), Charsets.UTF_8)
        pending.reset()
        return rest
    }

    private companion object {
        const val MAX_SEQUENCE_BYTES = 4
        const val CONTINUATION_MASK = 0xC0
        const val CONTINUATION = 0x80
        const val BYTE_MASK = 0xFF
        const val ASCII_LIMIT = 0x80
        const val TWO_BYTE_LEAD_LIMIT = 0xE0
        const val THREE_BYTE_LEAD_LIMIT = 0xF0

        /** Number of leading bytes that form complete characters. */
        fun completeLength(bytes: ByteArray): Int {
            var back = 1
            while (back <= minOf(MAX_SEQUENCE_BYTES, bytes.size)) {
                val b = bytes[bytes.size - back].toInt() and BYTE_MASK
                if ((b and CONTINUATION_MASK) != CONTINUATION) {
                    val needed = sequenceLength(b)
                    return if (back >= needed) bytes.size else bytes.size - back
                }
                back++
            }
            return bytes.size
        }

        // Byte lengths are fixed by the UTF-8 standard, so they are not tuning numbers.
        @Suppress("MagicNumber")
        fun sequenceLength(lead: Int): Int =
            when {
                lead < ASCII_LIMIT -> 1
                lead < TWO_BYTE_LEAD_LIMIT -> 2
                lead < THREE_BYTE_LEAD_LIMIT -> 3
                else -> 4
            }
    }
}
