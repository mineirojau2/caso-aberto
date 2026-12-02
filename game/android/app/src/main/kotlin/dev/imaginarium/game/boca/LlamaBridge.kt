package dev.imaginarium.game.boca

/** Kotlin side of the llama.cpp JNI bridge (src/main/cpp/llm_jni.cpp, a copy of the sample app's bridge). */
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
