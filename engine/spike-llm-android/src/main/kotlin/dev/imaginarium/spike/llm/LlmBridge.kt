package dev.imaginarium.spike.llm

/** Kotlin side of the llama.cpp JNI bridge (src/main/cpp/llm_jni.cpp). */
object LlmBridge {
    init {
        System.loadLibrary("llm_jni")
    }

    /** Returns a native handle, or 0 when the model cannot be loaded. */
    external fun nativeLoad(path: String): Long

    /** Returns UTF-8 bytes of the reply. */
    external fun nativeGenerate(
        handle: Long,
        prompt: String,
        maxTokens: Int,
    ): ByteArray

    /**
     * Streams the reply to [sink] piece by piece while decoding. Returns an empty array when it ran,
     * otherwise the error message as UTF-8 bytes.
     */
    external fun nativeGenerateStream(
        handle: Long,
        prompt: String,
        maxTokens: Int,
        sink: TokenSink,
    ): ByteArray

    external fun nativeFree(handle: Long)
}

/** Receives one raw UTF-8 piece per generated token. Return false to stop generation. */
interface TokenSink {
    fun onToken(piece: ByteArray): Boolean
}
