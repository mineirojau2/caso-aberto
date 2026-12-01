package dev.imaginarium.sample.dialogue

import dev.imaginarium.dialogue.ChatMessage
import dev.imaginarium.dialogue.Mouth
import dev.imaginarium.dialogue.chatMlPrompt

/** Boca v0 on the phone: Qwen2.5-0.5B-Instruct Q4_K_M through llama.cpp. Call [close] when done. */
class LlamaMouth private constructor(private var handle: Long) : Mouth {
    override val name = "Qwen2.5-0.5B-Instruct Q4_K_M (llama.cpp, arm64)"

    override fun generate(messages: List<ChatMessage>, maxNewTokens: Int): String {
        check(handle != 0L) { "model is closed" }
        val bytes = LlamaBridge.nativeGenerate(handle, chatMlPrompt(messages), maxNewTokens)
        return String(bytes, Charsets.UTF_8)
    }

    fun close() {
        if (handle != 0L) {
            LlamaBridge.nativeFree(handle)
            handle = 0L
        }
    }

    companion object {
        /** Null when the native library or the model file is not available. */
        fun loadOrNull(modelPath: String): LlamaMouth? = try {
            val handle = LlamaBridge.nativeLoad(modelPath)
            if (handle == 0L) null else LlamaMouth(handle)
        } catch (error: UnsatisfiedLinkError) {
            null
        }
    }
}
