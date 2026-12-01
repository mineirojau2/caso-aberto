package dev.imaginarium.spike.tts

/** JNI entry points for piper_jni.cpp. Internal use only (GPL-3.0 components). */
object TtsBridge {
    init {
        // Loaded first so libpiper_jni's dependency on libonnxruntime.so resolves from the APK.
        System.loadLibrary("onnxruntime")
        System.loadLibrary("piper_jni")
    }

    external fun nativeCreate(
        model: String,
        config: String,
        espeakParent: String,
    ): Long

    external fun nativeSynthesize(
        handle: Long,
        text: String,
    ): FloatArray?

    external fun nativeSampleRate(handle: Long): Int

    /** [first_chunk_us, total_us, chunks] of the last nativeSynthesize call. */
    external fun nativeLastTiming(handle: Long): LongArray

    external fun nativeFree(handle: Long)
}
