package dev.imaginarium.spike.vad

/**
 * Turns per-frame speech probabilities into speech start and end events.
 * Silero VAD gives one probability per 32 ms frame (512 samples at 16 kHz).
 * Two thresholds give hysteresis, so a probability that hovers near one threshold does not flicker.
 */
data class VadParams(
    val onThreshold: Double = 0.5,
    val offThreshold: Double = 0.35,
    /** 8 frames of 32 ms is 256 ms of speech before a start is reported. */
    val minSpeechFrames: Int = 8,
    /** 16 frames of 32 ms is 512 ms of silence before an end is reported. */
    val minSilenceFrames: Int = 16,
)

sealed interface VadEvent {
    /** Speech starts at [frame] (the first frame of the candidate run). */
    data class SpeechStart(
        val frame: Long,
    ) : VadEvent

    /**
     * The end is decided at [decidedAt]. The last speech frame is [lastSpeechFrame].
     * The endpoint for latency is the decision, because that is what the engine acts on.
     */
    data class SpeechEnd(
        val lastSpeechFrame: Long,
        val decidedAt: Long,
    ) : VadEvent
}

class VadStateMachine(
    private val params: VadParams = VadParams(),
) {
    var inSpeech = false
        private set
    private var candidateFrames = 0
    private var candidateStart = 0L
    private var silenceFrames = 0
    private var lastSpeechFrame = 0L
    private var frame = 0L

    /** Feeds one frame. Returns an event when the state changes, otherwise null. */
    fun onFrame(probability: Double): VadEvent? {
        val index = frame
        frame++
        return if (inSpeech) onSpeechFrame(probability, index) else onSilenceFrame(probability, index)
    }

    private fun onSilenceFrame(
        probability: Double,
        index: Long,
    ): VadEvent? {
        if (probability < params.onThreshold) {
            candidateFrames = 0
            return null
        }
        if (candidateFrames == 0) candidateStart = index
        candidateFrames++
        return if (candidateFrames < params.minSpeechFrames) null else startSpeech(index)
    }

    private fun startSpeech(index: Long): VadEvent.SpeechStart {
        inSpeech = true
        candidateFrames = 0
        silenceFrames = 0
        lastSpeechFrame = index
        return VadEvent.SpeechStart(candidateStart)
    }

    private fun onSpeechFrame(
        probability: Double,
        index: Long,
    ): VadEvent? {
        if (probability >= params.offThreshold) {
            silenceFrames = 0
            lastSpeechFrame = index
            return null
        }
        silenceFrames++
        return if (silenceFrames < params.minSilenceFrames) null else endSpeech(index)
    }

    private fun endSpeech(index: Long): VadEvent.SpeechEnd {
        inSpeech = false
        silenceFrames = 0
        return VadEvent.SpeechEnd(lastSpeechFrame = lastSpeechFrame, decidedAt = index)
    }
}
