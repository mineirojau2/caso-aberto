package dev.imaginarium.sample.dialogue

/** Kotlin side of the llama.cpp JNI bridge (src/main/cpp/llm_jni.cpp). */
object LlamaBridge {
    init {
        System.loadLibrary("llm_jni")
    }

    /** Returns a native handle, or 0 when the model cannot be loaded. */
    external fun nativeLoad(path: String): Long

    /** Returns UTF-8 bytes of the reply (greedy decoding). */
    external fun nativeGenerate(
        handle: Long,
        prompt: String,
        maxTokens: Int,
    ): ByteArray

    external fun nativeFree(handle: Long)
}
