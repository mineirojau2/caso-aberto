package dev.imaginarium.spike.pipeline.orchestration

import android.app.ActivityManager
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.media.AudioTrack
import android.os.BatteryManager
import com.casoaberto.engine.orchestrator.AudioChunk
import com.casoaberto.engine.orchestrator.Checker
import com.casoaberto.engine.orchestrator.Clock
import com.casoaberto.engine.orchestrator.DeviceSample
import com.casoaberto.engine.orchestrator.DialogAct
import com.casoaberto.engine.orchestrator.Ear
import com.casoaberto.engine.orchestrator.EarEvent
import com.casoaberto.engine.orchestrator.Mind
import com.casoaberto.engine.orchestrator.Mouth
import com.casoaberto.engine.orchestrator.Player
import com.casoaberto.engine.orchestrator.Voice
import com.casoaberto.engine.orchestrator.VoiceQuality
import dev.imaginarium.spike.pipeline.ConversationPipeline
import dev.imaginarium.spike.pipeline.Speaker
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.channels.trySendBlocking
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.channelFlow
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.isActive
import kotlinx.coroutines.withContext

/*
 * Adapters from the real native pipeline (whisper, Qwen, Piper) to the orchestrator interfaces.
 * Each adapter states what it cannot do yet; see docs/decisions/0002 and engine/orchestrator/README.md.
 */

/** Monotonic clock for the orchestrator. */
object SystemClock : Clock {
    override fun nowMs(): Long = System.nanoTime() / NANOS_PER_MS

    private const val NANOS_PER_MS = 1_000_000L
}

/**
 * Ear for one recorded clip. whisper.cpp here is batch, not streaming: it emits only a Final event and no
 * partials, so anticipation stays idle on this path. A live microphone needs streaming STT (a later step).
 */
class ClipEar(
    private val models: NativeModels,
    private val clip: FloatArray,
    private val clock: Clock,
) : Ear {
    override fun events(): Flow<EarEvent> =
        flow {
            val speechEndMs = clock.nowMs()
            val text = withContext(Dispatchers.Default) { models.transcribe(clip) }
            emit(EarEvent.Final(text, speechEndMs = speechEndMs))
        }
}

/**
 * Placeholder Mind: always answers with the same act and forgets nothing. The Phase 4 rule-based policy
 * lives in Python (training/caso_training/dialogue) and the learned policy is Phase 6; neither is on device yet.
 */
class ReplyMind : Mind {
    val commits = mutableListOf<String>()
    var interruptions = 0
        private set

    override fun predictIntent(text: String): String? = null

    override suspend fun decide(
        text: String,
        speculative: Boolean,
    ): DialogAct = DialogAct(intent = "answer", emotion = "neutral")

    override fun commit(
        utterance: String,
        act: DialogAct,
    ) {
        commits += utterance
    }

    override fun recordInterruption(sentenceIndex: Int) {
        interruptions++
    }
}

/**
 * Mouth on Qwen2.5-0.5B, streaming. Each decoded piece goes out as a token, so the orchestrator's sentence
 * splitter can hand the first sentence to the voice before generation ends. Generation stops when the
 * flow is cancelled (barge-in or a new turn). The Phase 4 label prefix ("Resposta:") is not stripped here.
 */
class QwenMouth(
    private val models: NativeModels,
    private val pipeline: ConversationPipeline,
) : Mouth {
    override fun speak(
        act: DialogAct,
        utterance: String,
    ): Flow<String> =
        channelFlow {
            if (!hasSpeech(utterance)) return@channelFlow
            val out = this
            val error =
                withContext(Dispatchers.Default) {
                    models.generateStream(pipeline.promptFor(utterance), MAX_TOKENS) { piece ->
                        out.trySendBlocking(piece).isSuccess && out.isActive
                    }
                }
            check(error == null) { "language model failed: $error" }
        }

    private companion object {
        const val MAX_TOKENS = 60
        val NON_SPEECH = Regex("\\[[^\\]]*]|\\([^)]*\\)|\\*[^*]*\\*")
        const val MIN_LETTERS = 3

        /** Same rule as ConversationPipeline: whisper writes "[Música]" for sound without speech. */
        fun hasSpeech(text: String): Boolean = text.replace(NON_SPEECH, " ").count { it.isLetter() } >= MIN_LETTERS
    }
}

/**
 * Fiscal stand-in: rejects brackets and the meta terms the persona must never say (CLAUDE.md rule 7 and the
 * persona check). It does not check facts against the truth table; that needs the Mundo module on device.
 */
object PersonaChecker : Checker {
    private val META =
        Regex("assistente|intelig[eê]ncia artificial|modelo de linguagem|como uma ia", RegexOption.IGNORE_CASE)

    override fun accepts(sentence: String): Boolean {
        val hasBrackets = sentence.contains('[') || sentence.contains(']')
        return !hasBrackets && !META.containsMatchIn(sentence)
    }
}

/** Voice on Piper (pt_BR cadu). Piper has one quality, so SIMPLE and FULL both use it for now. */
class PiperVoice(private val models: NativeModels) : Voice {
    override fun synthesize(
        sentence: String,
        act: DialogAct,
        quality: VoiceQuality,
    ): Flow<AudioChunk> =
        flow {
            val (samples, rate) = withContext(Dispatchers.Default) { models.synthesize(sentence) } ?: return@flow
            emit(AudioChunk(samples, rate))
        }
}

/** Plays one chunk on the device and suspends until it has finished; [stop] cuts it short (barge-in). */
class AudioTrackPlayer : Player {
    @Volatile
    private var track: AudioTrack? = null

    override suspend fun play(chunk: AudioChunk) {
        val started = Speaker.play(chunk.samples, chunk.sampleRate) ?: return
        track = started
        try {
            delay(chunk.samples.size * MS_PER_SECOND / chunk.sampleRate)
        } finally {
            runCatching { started.stop() }
            started.release()
            if (track === started) track = null
        }
    }

    override fun stop() {
        track?.let { runCatching { it.stop() } }
    }

    private companion object {
        const val MS_PER_SECOND = 1000L
    }
}

/** Reads RAM, battery level, charging state and temperature for the device profile. */
object AndroidDeviceSampler {
    fun sample(context: Context): DeviceSample {
        val memory = ActivityManager.MemoryInfo()
        context.getSystemService(ActivityManager::class.java).getMemoryInfo(memory)
        val battery = context.registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
        val level = battery?.getIntExtra(BatteryManager.EXTRA_LEVEL, -1) ?: -1
        val scale = battery?.getIntExtra(BatteryManager.EXTRA_SCALE, -1) ?: -1
        val status = battery?.getIntExtra(BatteryManager.EXTRA_STATUS, -1) ?: -1
        val tenthsC = battery?.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 0) ?: 0
        val percent = if (level >= 0 && scale > 0) level * PERCENT / scale else PERCENT
        val charging =
            status == BatteryManager.BATTERY_STATUS_CHARGING || status == BatteryManager.BATTERY_STATUS_FULL
        return DeviceSample(
            ramMb = (memory.totalMem / BYTES_PER_MB).toInt(),
            tempC = tenthsC / TENTHS,
            batteryPct = percent,
            charging = charging,
        )
    }

    private const val PERCENT = 100
    private const val TENTHS = 10f
    private const val BYTES_PER_MB = 1024L * 1024L
}
