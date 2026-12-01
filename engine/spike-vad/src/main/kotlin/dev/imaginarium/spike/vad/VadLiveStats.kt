package dev.imaginarium.spike.vad

import kotlin.math.log10
import kotlin.math.max
import kotlin.math.sqrt

/**
 * Counters written by the audio thread and read by the main thread for the live panel and the log.
 * Levels are RMS of the 16-bit samples in dBFS (0 dBFS is full scale).
 */
class VadLiveStats {
    data class Totals(
        val speechFrames: Long,
        val silenceFrames: Long,
        val segments: Int,
    )

    data class Window(
        val levelDbfs: Double,
        val maxProbability: Double,
    )

    private var speechFrames = 0L
    private var silenceFrames = 0L
    private var segments = 0
    private var windowSumSq = 0.0
    private var windowSamples = 0L
    private var windowMaxProb = 0.0
    private var meterSumSq = 0.0
    private var meterSamples = 0L

    @Synchronized
    fun recordFrame(
        probability: Double,
        samples: FloatArray,
        inSpeech: Boolean,
        segmentEnded: Boolean,
    ) {
        if (inSpeech) speechFrames++ else silenceFrames++
        if (segmentEnded) segments++
        for (s in samples) {
            val sq = s.toDouble() * s
            windowSumSq += sq
            meterSumSq += sq
        }
        windowSamples += samples.size
        meterSamples += samples.size
        if (probability > windowMaxProb) windowMaxProb = probability
    }

    @Synchronized
    fun totals(): Totals = Totals(speechFrames, silenceFrames, segments)

    /** Level in dBFS since the last call, or null when no samples arrived. Starts a new meter interval. */
    @Synchronized
    fun rollMeter(): Double? {
        if (meterSamples == 0L) return null
        val level = dbfs(meterSumSq, meterSamples)
        meterSumSq = 0.0
        meterSamples = 0
        return level
    }

    /** Level and largest probability since the last call, or null when no samples arrived. */
    @Synchronized
    fun rollWindow(): Window? {
        if (windowSamples == 0L) return null
        val window = Window(dbfs(windowSumSq, windowSamples), windowMaxProb)
        windowSumSq = 0.0
        windowSamples = 0
        windowMaxProb = 0.0
        return window
    }

    private fun dbfs(
        sumSq: Double,
        count: Long,
    ): Double = DB_PER_DECADE_POWER * log10(max(sqrt(sumSq / count), MIN_RMS))

    private companion object {
        const val DB_PER_DECADE_POWER = 20.0
        const val MIN_RMS = 1e-9
    }
}
