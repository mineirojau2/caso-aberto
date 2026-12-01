package dev.imaginarium.sample.dialogue

import dev.imaginarium.dialogue.ChatMessage
import dev.imaginarium.dialogue.Mouth
import dev.imaginarium.dialogue.chatMlPrompt

/** Boca v0 on the phone: Qwen2.5-0.5B-Instruct Q4_K_M through llama.cpp. Call [close] when done. */
class LlamaMouth private constructor(private var handle: Long) : Mouth {
    override val name = "Qwen2.5-0.5B-Instruct Q4_K_M (llama.cpp, arm64)"

    override fun generate(
        messages: List<ChatMessage>,
        maxNewTokens: Int,
    ): String {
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

    /** Outcome of loading the on-phone model: either a [mouth] or the [reason] it is not available. */
    sealed class LoadResult {
        class Loaded(val mouth: LlamaMouth) : LoadResult()

        class Unavailable(val reason: String) : LoadResult()
    }

    companion object {
        fun load(modelPath: String): LoadResult =
            try {
                val handle = LlamaBridge.nativeLoad(modelPath)
                if (handle == 0L) {
                    LoadResult.Unavailable("o modelo não pôde ser carregado")
                } else {
                    LoadResult.Loaded(LlamaMouth(handle))
                }
            } catch (error: LinkageError) {
                // Missing native library (for example an x86_64 emulator): the control Boca is used instead.
                LoadResult.Unavailable("biblioteca nativa indisponível: ${error.message}")
            }
    }
}
