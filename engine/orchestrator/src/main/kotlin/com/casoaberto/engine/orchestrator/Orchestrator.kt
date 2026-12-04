package com.casoaberto.engine.orchestrator

import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.cancelAndJoin
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.channels.ReceiveChannel
import kotlinx.coroutines.channels.SendChannel
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.emptyFlow
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch

data class OrchestratorConfig(
    /** Speech detected in the first milliseconds of playback is ignored (speaker echo at start). */
    val bargeInGraceMs: Long = 300,
    val fallbackSentence: String = "Prefiro não responder a isso.",
)

/**
 * Streams one player turn through Ear → Mind → Mouth → Checker → Voice → Player.
 *
 * Each stage runs in its own coroutine and talks through bounded channels, so a slow stage applies
 * backpressure instead of growing memory. A new final utterance or a barge-in cancels the current
 * response. Sentence N+1 is synthesized while sentence N plays.
 *
 * Each module is one constructor argument: the port count is the design, so LongParameterList is suppressed.
 *
 * Response jobs are launched in [scope]. [run] returns when the Ear's flow ends; the caller
 * keeps [scope] alive until the responses finish (tests use runTest, which waits for them).
 */
@Suppress("LongParameterList")
class Orchestrator(
    private val scope: CoroutineScope,
    private val clock: Clock,
    private val ear: Ear,
    private val mind: Mind,
    private val mouth: Mouth,
    private val checker: Checker,
    private val voice: Voice,
    private val player: Player,
    private val ui: UiSink,
    private val telemetry: TelemetrySink,
    private val profile: DeviceProfileController,
    private val config: OrchestratorConfig = OrchestratorConfig(),
    private val deviceSamples: Flow<DeviceSample> = emptyFlow(),
    val anticipationStats: AnticipationStats = AnticipationStats(),
) {
    private val anticipator = Anticipator(mind, mouth, scope, clock, anticipationStats)
    private var responseJob: Job? = null
    private var activeTurn: TurnState? = null
    private var turnCounter = 0

    @Volatile
    private var playbackStartedMs: Long? = null

    @Volatile
    private var currentSentenceIndex = -1

    suspend fun run() =
        coroutineScope {
            val sampling = launch { deviceSamples.collect { profile.update(it) } }
            ear.events().collect { handle(it) }
            sampling.cancel()
        }

    /** Waits for the response in progress, if any. Used by hosts and tests after [run] returns. */
    suspend fun awaitIdle() {
        responseJob?.join()
    }

    private suspend fun handle(event: EarEvent) {
        when (event) {
            is EarEvent.SpeechStart -> onSpeechStart()
            is EarEvent.Partial -> onPartial(event.text)
            is EarEvent.Final -> onFinal(event)
        }
    }

    private fun onPartial(text: String) {
        val settings = LevelSettings.of(profile.level)
        if (settings.anticipationEnabled) anticipator.onPartial(text, settings.stableAfterPartials)
    }

    /** Barge-in: the player talked over the character while it was speaking. */
    private fun onSpeechStart() {
        val job = responseJob?.takeIf { it.isActive }
        val started = playbackStartedMs
        if (job == null || started == null || clock.nowMs() - started < config.bargeInGraceMs) return
        activeTurn?.interrupted = true
        mind.recordInterruption(currentSentenceIndex)
        player.stop()
        job.cancel()
    }

    private suspend fun onFinal(event: EarEvent.Final) {
        responseJob?.cancelAndJoin()
        val settings = LevelSettings.of(profile.level)
        val turn = TurnState(++turnCounter, event.speechEndMs, settings.level)
        turn.sttFinalMs = clock.nowMs() - event.speechEndMs
        responseJob = scope.launch { respond(turn, event.text, settings) }
    }

    private suspend fun respond(
        turn: TurnState,
        utterance: String,
        settings: LevelSettings,
    ) {
        activeTurn = turn
        var finished = false
        try {
            coroutineScope {
                val sentences = Channel<Sentence>(settings.sentenceBuffer)
                val audio = Channel<SentenceAudio>(settings.audioBuffer)
                val prepared = anticipator.takeFor(utterance)
                turn.anticipated = prepared != null
                turn.anticipationSavedMs = prepared?.savedMs ?: 0L

                launch { produceText(turn, utterance, prepared, sentences) }
                launch { synthesize(turn, sentences, audio, settings) }
                launch { play(turn, audio) }
            }
            finished = true
        } finally {
            playbackStartedMs = null
            if (activeTurn === turn) activeTurn = null
            telemetry.record(turn.toMetrics(completed = finished))
        }
    }

    /** Mind (or prepared response) → Mouth tokens → sentences, checked and shown on screen. */
    private suspend fun produceText(
        turn: TurnState,
        utterance: String,
        prepared: Prepared?,
        out: SendChannel<Sentence>,
    ) {
        var index = 0

        suspend fun say(
            act: DialogAct,
            raw: String,
        ) {
            val accepted = checker.accepts(raw)
            if (!accepted) turn.rejectedSentences++
            val text = if (accepted) raw else config.fallbackSentence
            if (turn.firstSentenceMs < 0) turn.firstSentenceMs = clock.nowMs() - turn.speechEndMs
            ui.showSentence(text)
            out.send(Sentence(index++, act, text))
        }
        try {
            if (prepared != null) {
                mind.commit(utterance, prepared.act)
                turn.mindMs = 0L
                for (sentence in prepared.sentences) say(prepared.act, sentence)
            } else {
                val t0 = clock.nowMs()
                val act = mind.decide(utterance, speculative = false)
                turn.mindMs = clock.nowMs() - t0
                mind.commit(utterance, act)
                val splitter = SentenceSplitter()
                mouth.speak(act, utterance).collect { token ->
                    for (sentence in splitter.feed(token)) say(act, sentence)
                }
                splitter.flush()?.let { say(act, it) }
            }
        } finally {
            out.close()
        }
    }

    private suspend fun synthesize(
        turn: TurnState,
        input: ReceiveChannel<Sentence>,
        out: SendChannel<SentenceAudio>,
        settings: LevelSettings,
    ) {
        try {
            for (sentence in input) {
                voice.synthesize(sentence.text, sentence.act, settings.voiceQuality).collect { pcm ->
                    if (turn.ttsFirstSampleMs < 0) turn.ttsFirstSampleMs = clock.nowMs() - turn.speechEndMs
                    out.send(SentenceAudio(sentence.index, pcm))
                }
            }
        } finally {
            out.close()
        }
    }

    private suspend fun play(
        turn: TurnState,
        input: ReceiveChannel<SentenceAudio>,
    ) {
        for (chunk in input) {
            if (turn.firstAudioMs < 0) {
                turn.firstAudioMs = clock.nowMs() - turn.speechEndMs
                playbackStartedMs = clock.nowMs()
            }
            currentSentenceIndex = chunk.sentenceIndex
            player.play(chunk.pcm)
        }
    }

    private class TurnState(val id: Int, val speechEndMs: Long, val level: DeviceLevel) {
        var sttFinalMs = -1L
        var mindMs = -1L
        var firstSentenceMs = -1L
        var ttsFirstSampleMs = -1L
        var firstAudioMs = -1L
        var anticipated = false
        var anticipationSavedMs = 0L
        var rejectedSentences = 0
        var interrupted = false

        fun toMetrics(completed: Boolean) =
            TurnMetrics(
                turn = id,
                level = level,
                sttFinalMs = sttFinalMs,
                mindMs = mindMs,
                firstSentenceMs = firstSentenceMs,
                ttsFirstSampleMs = ttsFirstSampleMs,
                firstAudioMs = firstAudioMs,
                anticipated = anticipated,
                anticipationSavedMs = anticipationSavedMs,
                rejectedSentences = rejectedSentences,
                interrupted = interrupted,
                completed = completed,
            )
    }

    private data class Sentence(val index: Int, val act: DialogAct, val text: String)

    private data class SentenceAudio(val sentenceIndex: Int, val pcm: AudioChunk)
}
