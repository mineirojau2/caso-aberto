package dev.imaginarium.spike.pipeline

import android.util.Log
import android.view.View
import android.widget.TextView
import androidx.test.core.app.ActivityScenario
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import dev.imaginarium.spike.llm.LlmBridge
import dev.imaginarium.spike.stt.SttBridge
import dev.imaginarium.spike.stt.WavReader
import dev.imaginarium.spike.tts.VoiceFiles
import org.junit.Assert.assertTrue
import org.junit.BeforeClass
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import java.text.Normalizer
import kotlin.math.abs
import kotlin.math.sqrt

/**
 * Functional checks of the pipeline app on an Android EMULATOR (x86_64, CI only).
 *
 * Every line of output starts with "EMULATOR". These checks prove that the code runs and produces
 * the expected kind of output. They are NOT performance measurements (CLAUDE.md rule 1): timings
 * are never logged here. The CI script (engine/ci/run_emulator_checks.sh) copies the pinned models
 * (sha256 checked in the job) into the app's own files folder with run-as before the test starts:
 * the app process cannot read /data/local/tmp under SELinux.
 */
@RunWith(AndroidJUnit4::class)
class PipelineEmulatorTest {
    @Test
    fun appOpensWithModelsReady() {
        ActivityScenario.launch(PipelineActivity::class.java).use { scenario ->
            scenario.onActivity { activity ->
                val texts = visibleTexts(activity.window.decorView)
                log("app opened, status shown: ${texts.firstOrNull { it.startsWith("Modelos") } ?: "none"}")
                assertTrue("status should say the models are ready, got $texts", texts.contains(READY_STATUS))
            }
        }
    }

    @Test
    fun speechToTextTranscribesBundledClip() {
        val clip = WavReader.readPcm16Asset(context().assets, CLIP_ASSET)
        val handle = SttBridge.nativeLoad(modelPath("stt", ModelFiles.STT_NAME))
        assertTrue("whisper model did not load", handle != 0L)
        val transcript =
            try {
                String(SttBridge.nativeTranscribe(handle, clip, "pt"), Charsets.UTF_8).trim()
            } finally {
                SttBridge.nativeFree(handle)
            }
        val wer = wordErrorRate(EXPECTED_TRANSCRIPT, transcript)
        log("stt transcript=\"$transcript\" wer=${"%.3f".format(wer)} max=$MAX_WER")
        assertTrue("transcript too far from the reference (wer=$wer): \"$transcript\"", wer <= MAX_WER)
    }

    // The timeout is a hang guard, not a measurement: emulator timings are never results.
    @Test(timeout = LLM_TIMEOUT_MS)
    fun languageModelAnswersBundledQuestion() {
        val handle = LlmBridge.nativeLoad(modelPath("llm", ModelFiles.LLM_NAME))
        assertTrue("language model did not load", handle != 0L)
        val reply =
            try {
                val prompt = ConversationPipeline(context()).promptFor(BUNDLED_QUESTION)
                String(LlmBridge.nativeGenerate(handle, prompt, MAX_TOKENS), Charsets.UTF_8).trim()
            } finally {
                LlmBridge.nativeFree(handle)
            }
        val words = normalize(reply).split(' ')
        // Topic and fact are model-quality observations, logged but not asserted: the 0.5B model has
        // answered "São Paulo" here. This check is about the runtime working, not the model's knowledge.
        val onTopic = ON_TOPIC_WORDS.any { it in words }
        val factuallyRight = EXPECTED_ANSWER in words
        val readable = isReadableText(reply)
        log(
            "llm question=\"$BUNDLED_QUESTION\" reply=\"$reply\" readable=$readable " +
                "on_topic=$onTopic factually_right=$factuallyRight",
        )
        assertTrue("language model gave no reply", reply.count { it.isLetter() } >= MIN_LETTERS)
        assertTrue("reply is not readable text: \"$reply\"", readable)
    }

    @Test
    fun pipelineTurnProducesReplyAndAudibleSpeech() {
        val clip = WavReader.readPcm16Asset(context().assets, CLIP_ASSET)
        val pipeline = ConversationPipeline(context())
        val turn =
            try {
                pipeline.converse(clip)
            } finally {
                pipeline.close()
            }
        val peak = turn.samples.maxOfOrNull { abs(it) } ?: 0f
        val meanSquare =
            if (turn.samples.isEmpty()) 0.0 else turn.samples.sumOf { (it * it).toDouble() } / turn.samples.size
        val rms = sqrt(meanSquare).toFloat()
        val seconds = if (turn.sampleRate > 0) turn.samples.size.toFloat() / turn.sampleRate else 0f
        log(
            "pipeline transcript=\"${turn.transcript}\" reply=\"${turn.reply}\" " +
                "audio_s=${"%.2f".format(seconds)} peak=${"%.3f".format(peak)} rms=${"%.4f".format(rms)}",
        )
        assertTrue("pipeline produced no reply", turn.reply.count { it.isLetter() } >= MIN_LETTERS)
        assertTrue("speech is silent (peak=$peak)", peak >= MIN_PEAK)
        assertTrue("speech is silent (rms=$rms)", rms >= MIN_RMS)
        assertTrue("speech is too short (${seconds}s)", seconds >= MIN_SECONDS)
    }

    private fun log(message: String) {
        Log.i(TAG, "EMULATOR $message")
    }

    private fun visibleTexts(view: View): List<String> =
        when (view) {
            is TextView -> listOf(view.text.toString())
            is android.view.ViewGroup -> (0 until view.childCount).flatMap { visibleTexts(view.getChildAt(it)) }
            else -> emptyList()
        }

    private fun context() = InstrumentationRegistry.getInstrumentation().targetContext

    private fun modelPath(
        folder: String,
        name: String,
    ): String = File(context().filesDir, "$folder/$name").absolutePath

    companion object {
        private const val TAG = "EMULATOR"
        private const val CLIP_ASSET = "ref_pt_01.wav"
        private const val READY_STATUS = "Modelos prontos"
        private const val EXPECTED_TRANSCRIPT =
            "Eu estava na cozinha lavando a louça quando ouvi o barulho no quarto três."
        private const val BUNDLED_QUESTION = "Qual é a capital do Brasil?"
        private const val EXPECTED_ANSWER = "brasilia"
        private val ON_TOPIC_WORDS = listOf("capital", "brasil", "brasilia")
        private const val LLM_TIMEOUT_MS = 180_000L
        private const val MIN_READABLE_SHARE = 0.8

        /** Mostly letters, spaces and common punctuation: rules out empty, binary or token garbage. */
        fun isReadableText(text: String): Boolean {
            if (text.isBlank()) return false
            val readable = text.count { it.isLetter() || it.isWhitespace() || it in ".,;:!?'\"()-" }
            return readable.toDouble() / text.length >= MIN_READABLE_SHARE
        }

        private const val MAX_TOKENS = 60
        private const val MAX_WER = 0.25
        private const val MIN_PEAK = 0.05f
        private const val MIN_RMS = 0.005f
        private const val MIN_SECONDS = 0.5f
        private const val MIN_LETTERS = 3

        @JvmStatic
        @BeforeClass
        fun checkModelsStaged() {
            val files = InstrumentationRegistry.getInstrumentation().targetContext.filesDir
            val llm = File(files, "llm/${ModelFiles.LLM_NAME}")
            val stt = File(files, "stt/${ModelFiles.STT_NAME}")
            check(ModelFiles.ready(llm, ModelFiles.LLM_BYTES)) { "language model missing or incomplete: $llm" }
            check(ModelFiles.ready(stt, ModelFiles.STT_BYTES)) { "speech model missing or incomplete: $stt" }
            check(File(files, "piper/${VoiceFiles.MODEL_NAME}").isFile) { "Piper voice missing" }
            check(File(files, "piper/${VoiceFiles.CONFIG_NAME}").isFile) { "Piper voice config missing" }
        }

        /** Word error rate on normalized words (lower case, no accents, letters and digits only). */
        fun wordErrorRate(
            reference: String,
            hypothesis: String,
        ): Double {
            val ref = normalize(reference).split(' ').filter { it.isNotEmpty() }
            val hyp = normalize(hypothesis).split(' ').filter { it.isNotEmpty() }
            var prev = IntArray(hyp.size + 1) { it }
            for (i in 1..ref.size) {
                val cur = IntArray(hyp.size + 1)
                cur[0] = i
                for (j in 1..hyp.size) {
                    val sub = prev[j - 1] + if (ref[i - 1] == hyp[j - 1]) 0 else 1
                    cur[j] = minOf(sub, prev[j] + 1, cur[j - 1] + 1)
                }
                prev = cur
            }
            return prev[hyp.size].toDouble() / maxOf(ref.size, 1)
        }

        private fun normalize(text: String): String =
            Normalizer
                .normalize(text.lowercase(), Normalizer.Form.NFD)
                .replace(Regex("\\p{M}+"), "")
                .replace(Regex("[^a-z0-9]+"), " ")
                .trim()
    }
}
