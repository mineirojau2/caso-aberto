package dev.imaginarium.spike.tts

/** One synthesis run: the audio, the time spent loading the voice, and the timing it took. */
class Synthesis(
    val samples: FloatArray,
    val rate: Int,
    val loadMs: Long,
    val timing: Timing,
) {
    /** Times in milliseconds, PSS in kB; first chunk and total are measured in the JNI bridge. */
    class Timing(
        val firstChunkMs: Double,
        val totalMs: Double,
        val chunks: Int,
        val peakPssKb: Int,
    )
}
