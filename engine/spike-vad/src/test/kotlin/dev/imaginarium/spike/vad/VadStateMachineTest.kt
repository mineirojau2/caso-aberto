package dev.imaginarium.spike.vad

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Tests on fixed probability sequences. They check the logic, not device numbers. */
class VadStateMachineTest {
    private fun run(
        machine: VadStateMachine,
        probs: List<Double>,
    ): List<VadEvent> = probs.mapNotNull { machine.onFrame(it) }

    private fun frames(
        p: Double,
        n: Int,
    ): List<Double> = List(n) { p }

    @Test
    fun sustainedSpeechStartsAfterMinimumRun() {
        val events = run(VadStateMachine(), frames(0.9, 8))
        assertEquals(listOf<VadEvent>(VadEvent.SpeechStart(0)), events)
    }

    @Test
    fun shortBlipDoesNotStartSpeech() {
        val events = run(VadStateMachine(), frames(0.9, 7) + frames(0.1, 1))
        assertTrue(events.isEmpty())
    }

    @Test
    fun endIsDecidedAfterMinimumSilence() {
        val machine = VadStateMachine()
        val probs = frames(0.9, 10) + frames(0.1, 16)
        val events = run(machine, probs)
        assertEquals(VadEvent.SpeechStart(0), events[0])
        // Last speech frame is 9. Silence of 16 frames is counted from frame 10, so the decision is at frame 25.
        assertEquals(VadEvent.SpeechEnd(lastSpeechFrame = 9, decidedAt = 25), events[1])
        assertEquals(2, events.size)
    }

    @Test
    fun shortSilenceInsideSpeechDoesNotEnd() {
        val probs = frames(0.9, 10) + frames(0.1, 15) + frames(0.9, 5) + frames(0.1, 16)
        val events = run(VadStateMachine(), probs)
        assertEquals(2, events.size)
        assertTrue(events[1] is VadEvent.SpeechEnd)
    }

    @Test
    fun probabilityBetweenThresholdsKeepsSpeechOn() {
        // 0.4 is above the off threshold (0.35) but below the on threshold (0.5): speech must not end.
        val probs = frames(0.9, 10) + frames(0.4, 100)
        val events = run(VadStateMachine(), probs)
        assertEquals(listOf<VadEvent>(VadEvent.SpeechStart(0)), events)
    }

    @Test
    fun silenceAloneNeverStarts() {
        assertNull(VadStateMachine().onFrame(0.1))
        assertTrue(run(VadStateMachine(), frames(0.2, 200)).isEmpty())
    }
}
