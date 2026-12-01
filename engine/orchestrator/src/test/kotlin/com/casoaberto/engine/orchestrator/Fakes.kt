package com.casoaberto.engine.orchestrator

import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.FlowCollector
import kotlinx.coroutines.flow.flow

class FakeMind(
    private val intentOf: (String) -> String? = { null },
    private val decideDelayMs: Long = 0,
) : Mind {
    val decides = mutableListOf<Pair<String, Boolean>>()
    val commits = mutableListOf<String>()
    val interruptions = mutableListOf<Int>()

    override fun predictIntent(text: String): String? = intentOf(text)

    override suspend fun decide(
        text: String,
        speculative: Boolean,
    ): DialogAct {
        decides += text to speculative
        delay(decideDelayMs)
        return DialogAct(intent = intentOf(text) ?: "intent", emotion = "neutral")
    }

    override fun commit(
        utterance: String,
        act: DialogAct,
    ) {
        commits += utterance
    }

    override fun recordInterruption(sentenceIndex: Int) {
        interruptions += sentenceIndex
    }
}

class FakeMouth(private val script: suspend FlowCollector<String>.() -> Unit) : Mouth {
    override fun speak(
        act: DialogAct,
        utterance: String,
    ): Flow<String> = flow(script)
}

class FakePlayer(private val clock: Clock, private val playMs: Long) : Player {
    val playedAt = mutableListOf<Long>()
    var stops = 0

    override suspend fun play(chunk: AudioChunk) {
        playedAt += clock.nowMs()
        delay(playMs)
    }

    override fun stop() {
        stops++
    }
}

class RecordingTelemetry : TelemetrySink {
    val rows = mutableListOf<TurnMetrics>()

    override fun record(metrics: TurnMetrics) {
        rows += metrics
    }
}
