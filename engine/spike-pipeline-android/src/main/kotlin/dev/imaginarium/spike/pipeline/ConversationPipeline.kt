package dev.imaginarium.spike.pipeline

import android.content.Context
import dev.imaginarium.spike.llm.LlmBridge
import dev.imaginarium.spike.stt.SttBridge
import dev.imaginarium.spike.tts.EspeakData
import dev.imaginarium.spike.tts.TtsBridge
import dev.imaginarium.spike.tts.VoiceFiles
import java.io.File

/**
 * One conversation turn: speech -> text (whisper) -> reply (Qwen, llama.cpp) -> speech (Piper).
 * The three models stay loaded after the first turn, as they would in the app.
 */
class ConversationPipeline(
    private val context: Context,
) {
    private val llmFile = File(context.filesDir, "llm/${ModelFiles.LLM_NAME}")
    private val sttFile = File(context.filesDir, "stt/${ModelFiles.STT_NAME}")
    private val piperDir = File(context.filesDir, "piper")
    private val voiceFile = File(piperDir, VoiceFiles.MODEL_NAME)
    private val voiceConfig = File(piperDir, VoiceFiles.CONFIG_NAME)

    private var llmHandle = 0L
    private var sttHandle = 0L
    private var ttsHandle = 0L

    /** The reply and the audio of one turn, with the time of each stage in milliseconds. */
    data class Turn(
        val transcript: String,
        val reply: String,
        val samples: FloatArray,
        val sampleRate: Int,
        val loadMs: Long,
        val sttMs: Long,
        val llmMs: Long,
        val ttsMs: Long,
    )

    fun modelsReady(): Boolean =
        ModelFiles.ready(llmFile, ModelFiles.LLM_BYTES) &&
            ModelFiles.ready(sttFile, ModelFiles.STT_BYTES) &&
            voiceFile.exists() &&
            voiceConfig.exists()

    fun downloadModels() {
        ModelFiles.fetch(ModelFiles.LLM_URL, llmFile, ModelFiles.LLM_SHA256)
        ModelFiles.fetch(ModelFiles.STT_URL, sttFile, ModelFiles.STT_SHA256)
        VoiceFiles.fetchAll(piperDir)
    }

    /** Runs one turn. Call from a worker thread, never from the UI thread. */
    fun converse(speech: FloatArray): Turn {
        val loadMs = loadAll()

        val sttStart = System.nanoTime()
        val transcript = String(SttBridge.nativeTranscribe(sttHandle, speech, "pt"), Charsets.UTF_8).trim()
        val sttMs = millisSince(sttStart)
        if (!containsSpeech(transcript)) {
            return Turn(transcript, "", FloatArray(0), 0, loadMs, sttMs, 0, 0)
        }

        val llmStart = System.nanoTime()
        val replyBytes = LlmBridge.nativeGenerate(llmHandle, promptFor(transcript), MAX_TOKENS)
        val reply = String(replyBytes, Charsets.UTF_8).trim().replace(LABEL_PREFIX, "").trim()
        val llmMs = millisSince(llmStart)

        val ttsStart = System.nanoTime()
        val samples = TtsBridge.nativeSynthesize(ttsHandle, reply) ?: error("síntese falhou (veja o log)")
        val ttsMs = millisSince(ttsStart)
        return Turn(transcript, reply, samples, TtsBridge.nativeSampleRate(ttsHandle), loadMs, sttMs, llmMs, ttsMs)
    }

    fun close() {
        if (llmHandle != 0L) LlmBridge.nativeFree(llmHandle)
        if (sttHandle != 0L) SttBridge.nativeFree(sttHandle)
        if (ttsHandle != 0L) TtsBridge.nativeFree(ttsHandle)
        llmHandle = 0L
        sttHandle = 0L
        ttsHandle = 0L
    }

    /** Loads whatever is not loaded yet and returns the time it took (0 when all were loaded). */
    private fun loadAll(): Long {
        val started = System.nanoTime()
        if (sttHandle == 0L) {
            sttHandle = SttBridge.nativeLoad(sttFile.absolutePath)
            check(sttHandle != 0L) { "modelo de voz para texto não carregou" }
        }
        if (llmHandle == 0L) {
            llmHandle = LlmBridge.nativeLoad(llmFile.absolutePath)
            check(llmHandle != 0L) { "modelo de linguagem não carregou" }
        }
        if (ttsHandle == 0L) {
            EspeakData.ensureCopied(context.assets, piperDir)
            ttsHandle =
                TtsBridge.nativeCreate(voiceFile.absolutePath, voiceConfig.absolutePath, piperDir.absolutePath)
            check(ttsHandle != 0L) { "voz não carregou" }
        }
        return millisSince(started)
    }

    /** Qwen2.5-Instruct expects its chat template; without it the model echoes and answers oddly. */
    internal fun promptFor(transcript: String): String =
        "<|im_start|>system\n$SYSTEM_PROMPT<|im_end|>\n<|im_start|>user\n$transcript<|im_end|>\n<|im_start|>assistant\n"

    private fun millisSince(startedNanos: Long): Long = (System.nanoTime() - startedNanos) / NANOS_PER_MS

    private companion object {
        const val MAX_TOKENS = 60
        const val SYSTEM_PROMPT =
            "Você é um assistente que responde em português, em uma ou duas frases curtas. " +
                "Nunca use colchetes, marcadores ou nomes entre colchetes. " +
                "Se não entender a pergunta, diga que não entendeu."
        val LABEL_PREFIX = Regex("^(resposta:\\s*)+", RegexOption.IGNORE_CASE)
        val NON_SPEECH = Regex("\\[[^\\]]*]|\\([^)]*\\)|\\*[^*]*\\*")
        const val MIN_LETTERS = 3

        /** Whisper writes "[Música]" or "(ruído)" for sound without speech; those are not a question. */
        fun containsSpeech(text: String): Boolean = text.replace(NON_SPEECH, " ").count { it.isLetter() } >= MIN_LETTERS

        const val NANOS_PER_MS = 1_000_000L
    }
}
