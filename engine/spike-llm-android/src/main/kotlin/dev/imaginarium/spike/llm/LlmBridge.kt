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

    external fun nativeFree(handle: Long)
}
