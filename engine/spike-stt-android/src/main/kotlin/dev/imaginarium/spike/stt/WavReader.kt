package dev.imaginarium.spike.stt

import android.content.res.AssetManager
import java.nio.ByteBuffer
import java.nio.ByteOrder

/** Minimal WAV reader for the spike's test clip (16-bit PCM, mono). */
object WavReader {
    /** Reads a 16-bit PCM mono WAV from assets and returns it as floats in [-1, 1]. */
    fun readPcm16Asset(
        assets: AssetManager,
        name: String,
    ): FloatArray {
        val bytes = assets.open(name).use { it.readBytes() }
        val buffer = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
        val dataOffset = findDataChunk(bytes)
        check(dataOffset > 0) { "WAV sem bloco data" }
        buffer.position(dataOffset)
        val count = (bytes.size - dataOffset) / BYTES_PER_SAMPLE
        return FloatArray(count) { buffer.short.toFloat() / PCM_SCALE }
    }

    private fun findDataChunk(bytes: ByteArray): Int {
        var pos = RIFF_HEADER_BYTES
        while (pos + CHUNK_HEADER_BYTES <= bytes.size) {
            val id = String(bytes, pos, ID_BYTES, Charsets.US_ASCII)
            val size = ByteBuffer.wrap(bytes, pos + ID_BYTES, SIZE_BYTES).order(ByteOrder.LITTLE_ENDIAN).int
            if (id == "data") return pos + CHUNK_HEADER_BYTES
            pos += CHUNK_HEADER_BYTES + size
        }
        return -1
    }

    private const val RIFF_HEADER_BYTES = 12
    private const val CHUNK_HEADER_BYTES = 8
    private const val ID_BYTES = 4
    private const val SIZE_BYTES = 4
    private const val BYTES_PER_SAMPLE = 2
    private const val PCM_SCALE = 32768f
}
