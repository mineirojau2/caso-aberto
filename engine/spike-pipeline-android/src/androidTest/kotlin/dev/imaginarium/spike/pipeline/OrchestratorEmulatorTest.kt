package dev.imaginarium.spike.pipeline

import android.util.Log
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.casoaberto.engine.orchestrator.AudioChunk
import com.casoaberto.engine.orchestrator.CsvTelemetrySink
import com.casoaberto.engine.orchestrator.DeviceProfileController
import com.casoaberto.engine.orchestrator.MeasurementEnvironment
import com.casoaberto.engine.orchestrator.Orchestrator
import com.casoaberto.engine.orchestrator.OrchestratorConfig
import com.casoaberto.engine.orchestrator.Player
import com.casoaberto.engine.orchestrator.ProfileConfig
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
            try {
                models.load()
                val orchestrator =
                    Orchestrator(
                        scope = scope,
                        clock = SystemClock,
                        ear = ClipEar(models, clip, SystemClock),
                        mind = mind,
                        mouth = QwenMouth(models, ConversationPipeline(context)),
                        checker = PersonaChecker,
                        voice = PiperVoice(models),
                        player = player,
                        ui = { shown += it },
                        telemetry = CsvTelemetrySink(telemetryFile, MeasurementEnvironment.EMULATOR),
                        profile = DeviceProfileController(ProfileConfig(), AndroidDeviceSampler.sample(context)),
                        config = OrchestratorConfig(),
                    )
                orchestrator.run()
                orchestrator.awaitIdle()

                val row = telemetryFile.readLines().last()
                log("turn row=\"$row\" shown=\"${shown.joinToString(" | ")}\" chunks=${player.chunks}")
                assertTrue("the turn produced no text on screen", shown.isNotEmpty())
                assertTrue("the turn produced no audio", player.chunks > 0)
                assertEquals("the turn should complete", "true", row.split(",").last())
                assertTrue("the turn should keep the EMULATOR label", row.startsWith("EMULATOR,1,"))
                assertEquals("the reply should be committed to the mind", 1, mind.commits.size)
            } finally {
                scope.cancel()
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
    }
}
