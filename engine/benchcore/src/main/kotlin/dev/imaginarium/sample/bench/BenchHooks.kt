package dev.imaginarium.sample.bench

/**
 * The engine calls these at the two points the bench measures (CLAUDE.md, section 9):
 * the end of the player's speech detected by the VAD, and the first audio sample of the reply.
 * Outside a bench session they do nothing.
 */
object BenchHooks {
    @Volatile
    var recorder: BenchRecorder? = null

    fun endOfSpeech(turn: Int) {
        recorder?.mark("end_of_speech", turn)
    }

    fun firstAudio(turn: Int) {
        recorder?.mark("first_audio", turn)
    }
}
