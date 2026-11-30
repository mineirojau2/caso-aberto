package dev.imaginarium.spike.vad

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

private const val FRAME = 512

class VadLiveStatsTest {
    @Test
    fun halfScaleSignalIsMinusSixDbfs() {
        val stats = VadLiveStats()
        val frame = FloatArray(FRAME) { 0.5f }
        stats.recordFrame(0.9, frame, inSpeech = true, segmentEnded = false)
        assertEquals(-6.0206, stats.rollMeter()!!, 0.001)
    }

    @Test
    fun meterIntervalResetsAfterRoll() {
        val stats = VadLiveStats()
        assertNull(stats.rollMeter())
        stats.recordFrame(0.1, FloatArray(FRAME), inSpeech = false, segmentEnded = false)
        assertEquals(true, stats.rollMeter()!! < -100.0)
        assertNull(stats.rollMeter())
    }

    @Test
    fun countsSpeechSilenceAndSegments() {
        val stats = VadLiveStats()
        val frame = FloatArray(FRAME)
        stats.recordFrame(0.9, frame, inSpeech = true, segmentEnded = false)
        stats.recordFrame(0.1, frame, inSpeech = false, segmentEnded = true)
        stats.recordFrame(0.1, frame, inSpeech = false, segmentEnded = false)
        val totals = stats.totals()
        assertEquals(1L, totals.speechFrames)
        assertEquals(2L, totals.silenceFrames)
        assertEquals(1, totals.segments)
    }

    @Test
    fun windowKeepsMaxProbabilityUntilRolled() {
        val stats = VadLiveStats()
        val frame = FloatArray(FRAME) { 0.1f }
        stats.recordFrame(0.3, frame, inSpeech = false, segmentEnded = false)
        stats.recordFrame(0.7, frame, inSpeech = false, segmentEnded = false)
        stats.recordFrame(0.2, frame, inSpeech = false, segmentEnded = false)
        val window = stats.rollWindow()!!
        assertEquals(0.7, window.maxProbability, 1e-9)
        assertNull(stats.rollWindow())
    }
}
