package dev.imaginarium.spike.pipeline

import android.util.Log
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.casoaberto.engine.orchestrator.AudioChunk
import com.casoaberto.engine.orchestrator.CsvTelemetrySink
import com.casoaberto.engine.orchestrator.DeviceProfileController
import com.casoaberto.engine.orchestrator.DialogAct
import com.casoaberto.engine.orchestrator.MeasurementEnvironment
import com.casoaberto.engine.orchestrator.Mouth
import com.casoaberto.engine.orchestrator.Orchestrator
import com.casoaberto.engine.orchestrator.OrchestratorConfig
import com.casoaberto.engine.orchestrator.Player
import com.casoaberto.engine.orchestrator.ProfileConfig
import com.casoaberto.engine.orchestrator.SentenceSplitter
import dev.imaginarium.spike.pipeline.orchestration.AndroidDeviceSampler
import dev.imaginarium.spike.pipeline.orchestration.ClipEar
import dev.imaginarium.spike.pipeline.orchestration.NativeModels
import dev.imaginarium.spike.pipeline.orchestration.PersonaChecker
import dev.imaginarium.spike.pipeline.orchestration.PiperVoice
import dev.imaginarium.spike.pipeline.orchestration.QwenMouth
import dev.imaginarium.spike.pipeline.orchestration.ReplyMind
import dev.imaginarium.spike.pipeline.orchestration.SystemClock
import dev.imaginarium.spike.stt.WavReader
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.flow.onCompletion
import kotlinx.coroutines.flow.onEach
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File

/**
 * One full turn of the orchestrator on the REAL native models (whisper -> Qwen -> Piper) on an
 * x86_64 emulator, through the adapters in dev.imaginarium.spike.pipeline.orchestration.
 *
 * EMULATOR only: these checks prove that the orchestrator wires the real pipeline and produces the
 * right kind of output. Timings are written to the CSV only as EMULATOR rows and are never results.
 * The player is a recording stub, so this test does not depend on the emulator's audio device.
 */
@RunWith(AndroidJUnit4::class)
class OrchestratorEmulatorTest {
    @Test(timeout = TURN_TIMEOUT_MS)
    fun oneTurnOnRealModelsThroughTheOrchestrator() =
        runBlocking {
            val context = InstrumentationRegistry.getInstrumentation().targetContext
            val clip = WavReader.readPcm16Asset(context.assets, CLIP_ASSET)
            val models = NativeModels(context)
            val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)
            val telemetryFile = File(context.filesDir, "EMULATOR_orchestrator_turns.csv").apply { delete() }
            val shown = mutableListOf<String>()
            val player = RecordingPlayer()
            val mind = ReplyMind()
            val events = mutableListOf<String>()
            val qwen = QwenMouth(models, ConversationPipeline(context))
            val observedMouth =
                Mouth { act, utterance ->
                    qwen
                        .speak(act, utterance)
                        .onEach { events += "token" }
                        .onCompletion { events += "done" }
                }
            try {
                models.load()
                val orchestrator =
                    Orchestrator(
                        scope = scope,
                        clock = SystemClock,
                        ear = ClipEar(models, clip, SystemClock),
                        mind = mind,
                        mouth = observedMouth,
                        checker = PersonaChecker,
                        voice = PiperVoice(models),
                        player = player,
                        ui = {
                            shown += it
                            events += "ui"
                        },
                        telemetry = CsvTelemetrySink(telemetryFile, MeasurementEnvironment.EMULATOR),
                        profile = DeviceProfileController(ProfileConfig(), AndroidDeviceSampler.sample(context)),
                        config = OrchestratorConfig(),
                    )
                orchestrator.run()
                orchestrator.awaitIdle()

                val row = telemetryFile.readLines().last()
                log("turn row=\"$row\" shown=\"${shown.joinToString(" | ")}\" chunks=${player.chunks}")
                assertStreaming(events, shown)
                assertTrue("the turn produced no audio", player.chunks > 0)
                assertEquals("the turn should complete", "true", row.split(",").last())
                assertTrue("the turn should keep the EMULATOR label", row.startsWith("EMULATOR,1,"))
                assertEquals("the reply should be committed to the mind", 1, mind.commits.size)
            } finally {
                scope.cancel()
                models.close()
            }
        }

    /**
     * Functional checks of streaming: the reply arrives in several pieces, and when it has more than one
     * sentence the first one reaches the screen (and so the voice) before generation ends.
     */
    private fun assertStreaming(
        events: List<String>,
        shown: List<String>,
    ) {
        val tokens = events.count { it == "token" }
        val firstUi = events.indexOf("ui")
        val generationDone = events.indexOf("done")
        log("stream tokens=$tokens first_sentence_before_done=${firstUi in 0 until generationDone}")
        assertTrue("the turn produced no text on screen", shown.isNotEmpty())
        assertTrue("the reply should stream in several pieces, got $tokens", tokens > 1)
        if (shown.size > 1) {
            assertTrue("the first sentence should reach the voice before generation ends", firstUi < generationDone)
        }
    }

    /**
     * The sentence splitter must complete a sentence before the last token arrives: the voice can start on
     * the first sentence while Qwen is still writing the second. The prompt asks for two sentences.
     */
    @Test(timeout = TURN_TIMEOUT_MS)
    fun firstSentenceCompletesBeforeTheLastTokenArrives() =
        runBlocking {
            val context = InstrumentationRegistry.getInstrumentation().targetContext
            val models = NativeModels(context)
            try {
                models.load()
                val events = mutableListOf<String>()
                val sentences = mutableListOf<String>()
                val splitter = SentenceSplitter()
                QwenMouth(models, ConversationPipeline(context))
                    .speak(DialogAct(intent = "answer", emotion = "neutral"), TWO_SENTENCE_REQUEST)
                    .collect { token ->
                        events += "token"
                        splitter.feed(token).forEach {
                            events += "sentence"
                            sentences += it
                        }
                    }
                splitter.flush()?.let { sentences += it }
                val firstSentence = events.indexOf("sentence")
                val lastToken = events.lastIndexOf("token")
                val tokens = events.count { it == "token" }
                val early = firstSentence in 0 until lastToken
                log(
                    "two-sentence stream tokens=$tokens sentences=${sentences.size} " +
                        "first_sentence_before_last_token=$early reply=\"${sentences.joinToString(" ")}\"",
                )
                assertTrue("the reply should stream in several pieces", tokens > 1)
                assertTrue("no sentence completed before the last token", firstSentence in 0 until lastToken)
            } finally {
                models.close()
            }
        }

    /** Counts audio chunks instead of playing them: no audio device is needed on the emulator. */
    private class RecordingPlayer : Player {
        var chunks = 0

        override suspend fun play(chunk: AudioChunk) {
            chunks++
        }

        override fun stop() {
            // Nothing is playing: chunks are only counted.
        }
    }

    private fun log(message: String) {
        Log.i(TAG, "EMULATOR $message")
    }

    private companion object {
        const val TAG = "EMULATOR"
        const val CLIP_ASSET = "ref_pt_01.wav"
        const val TURN_TIMEOUT_MS = 300_000L
        const val TWO_SENTENCE_REQUEST = "Conte duas frases curtas sobre a cozinha de uma pensão antiga."
    }
}
