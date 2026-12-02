package com.casoaberto.engine.orchestrator

import kotlinx.coroutines.flow.Flow

/** Monotonic clock in milliseconds. Injected so tests can run on virtual time. */
fun interface Clock {
    fun nowMs(): Long
}

/** Events the Ear (VAD + STT) sends to the orchestrator. */
sealed interface EarEvent {
    /** VAD detected the start of speech. */
    data class SpeechStart(val atMs: Long) : EarEvent

    /** Partial STT hypothesis while the player is still talking. */
    data class Partial(val text: String) : EarEvent

    /** VAD detected the end of speech and STT produced the final text. */
    data class Final(val text: String, val speechEndMs: Long) : EarEvent
}

fun interface Ear {
    fun events(): Flow<EarEvent>
}

/** Output of the Mind: what the character does next. */
data class DialogAct(val intent: String, val emotion: String)

interface Mind {
    /** Cheap and free of side effects. Null when the text does not show a clear intent yet. */
    fun predictIntent(text: String): String?

    /** speculative = true means this is an anticipation: the call must not change beliefs. */
    suspend fun decide(
        text: String,
        speculative: Boolean,
    ): DialogAct

    /** Records the turn in the player's beliefs once the response is actually taken. */
    fun commit(
        utterance: String,
        act: DialogAct,
    )

    /** The player talked over the character after sentence [sentenceIndex] of the response. */
    fun recordInterruption(sentenceIndex: Int)
}

fun interface Mouth {
    /** Streams the character's text as tokens. */
    fun speak(
        act: DialogAct,
        utterance: String,
    ): Flow<String>
}

/** Fiscal: true when a sentence agrees with the truth table and the dialog act. */
fun interface Checker {
    fun accepts(sentence: String): Boolean
}

enum class VoiceQuality { FULL, SIMPLE }

/** Mono float PCM in [-1, 1] at [sampleRate] Hz. */
class AudioChunk(val samples: FloatArray, val sampleRate: Int)

fun interface Voice {
    /** Streams PCM audio for one sentence. */
    fun synthesize(
        sentence: String,
        act: DialogAct,
        quality: VoiceQuality,
    ): Flow<AudioChunk>
}

interface Player {
    /** Plays one PCM chunk. Suspends until the chunk has been handed to the audio device. */
    suspend fun play(chunk: AudioChunk)

    /** Stops the audio device at once (barge-in). */
    fun stop()
}

/** Text is shown on screen in every device profile, including economy. */
fun interface UiSink {
    fun showSentence(sentence: String)
}
