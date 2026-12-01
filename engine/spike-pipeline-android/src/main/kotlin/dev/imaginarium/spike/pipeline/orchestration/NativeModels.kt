package dev.imaginarium.spike.pipeline.orchestration

import android.content.Context
import dev.imaginarium.spike.llm.LlmBridge
import dev.imaginarium.spike.llm.TokenSink
import dev.imaginarium.spike.pipeline.ModelFiles
import dev.imaginarium.spike.stt.SttBridge
import dev.imaginarium.spike.tts.EspeakData
import dev.imaginarium.spike.tts.TtsBridge
import dev.imaginarium.spike.tts.VoiceFiles
import java.io.File

/**
 * Owns the three native models (whisper, Qwen, Piper) for the orchestrator adapters.
 * Same files and pinned sha256 as [dev.imaginarium.spike.pipeline.ConversationPipeline].
 * Each method is synchronized: the native handles are used one call at a time.
 */
class NativeModels(private val context: Context) {
    private val sttFile = File(context.filesDir, "stt/${ModelFiles.STT_NAME}")
    private val llmFile = File(context.filesDir, "llm/${ModelFiles.LLM_NAME}")
    private val piperDir = File(context.filesDir, "piper")
    private val voiceFile = File(piperDir, VoiceFiles.MODEL_NAME)
    private val voiceConfig = File(piperDir, VoiceFiles.CONFIG_NAME)

    private var sttHandle = 0L
    private var llmHandle = 0L
    private var ttsHandle = 0L

    /** Loads the three models. Throws if a file is missing or a model does not load. */
    @Synchronized
    fun load() {
        check(ModelFiles.ready(sttFile, ModelFiles.STT_BYTES)) { "speech model missing: $sttFile" }
        check(ModelFiles.ready(llmFile, ModelFiles.LLM_BYTES)) { "language model missing: $llmFile" }
        check(voiceFile.isFile && voiceConfig.isFile) { "Piper voice missing in $piperDir" }
        if (sttHandle == 0L) {
            sttHandle = SttBridge.nativeLoad(sttFile.absolutePath)
            check(sttHandle != 0L) { "speech model did not load" }
        }
        if (llmHandle == 0L) {
            llmHandle = LlmBridge.nativeLoad(llmFile.absolutePath)
            check(llmHandle != 0L) { "language model did not load" }
        }
        if (ttsHandle == 0L) {
            EspeakData.ensureCopied(context.assets, piperDir)
            ttsHandle = TtsBridge.nativeCreate(voiceFile.absolutePath, voiceConfig.absolutePath, piperDir.absolutePath)
            check(ttsHandle != 0L) { "Piper voice did not load" }
        }
    }

    /** 16 kHz mono floats in, Portuguese transcript out. */
    @Synchronized
    fun transcribe(samples: FloatArray): String {
        check(sttHandle != 0L) { "call load() first" }
        return String(SttBridge.nativeTranscribe(sttHandle, samples, "pt"), Charsets.UTF_8).trim()
    }

    @Synchronized
    fun generate(
        prompt: String,
        maxTokens: Int,
    ): String {
        check(llmHandle != 0L) { "call load() first" }
        return String(LlmBridge.nativeGenerate(llmHandle, prompt, maxTokens), Charsets.UTF_8).trim()
    }

    /**
     * Streams the reply through [onText] as it is decoded. [onText] returns false to stop generation.
     * Returns null when generation ran, otherwise the native error message.
     */
    @Synchronized
    fun generateStream(
        prompt: String,
        maxTokens: Int,
        onText: (String) -> Boolean,
    ): String? {
        check(llmHandle != 0L) { "call load() first" }
        val joiner = Utf8Joiner()
        var stopped = false
        val sink =
            object : TokenSink {
                override fun onToken(piece: ByteArray): Boolean {
                    val text = joiner.push(piece) ?: return true
                    stopped = !onText(text)
                    return !stopped
                }
            }
        val error = LlmBridge.nativeGenerateStream(llmHandle, prompt, maxTokens, sink)
        if (!stopped) joiner.flush()?.let { onText(it) }
        return if (error.isEmpty()) null else String(error, Charsets.UTF_8)
    }

    /** Mono float samples and their sample rate, or null when Piper fails (see its log). */
    @Synchronized
    fun synthesize(text: String): Pair<FloatArray, Int>? {
        check(ttsHandle != 0L) { "call load() first" }
        val samples = TtsBridge.nativeSynthesize(ttsHandle, text) ?: return null
        return samples to TtsBridge.nativeSampleRate(ttsHandle)
    }

    @Synchronized
    fun close() {
        if (llmHandle != 0L) LlmBridge.nativeFree(llmHandle)
        if (sttHandle != 0L) SttBridge.nativeFree(sttHandle)
        if (ttsHandle != 0L) TtsBridge.nativeFree(ttsHandle)
        llmHandle = 0L
        sttHandle = 0L
        ttsHandle = 0L
    }
}
