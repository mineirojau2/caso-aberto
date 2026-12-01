package dev.imaginarium.spike.stt

/** Kotlin side of the whisper.cpp JNI bridge (src/main/cpp/stt_jni.cpp). */
object SttBridge {
    init {
        System.loadLibrary("stt_jni")
    }

    /** Returns a native handle, or 0 when the model cannot be loaded. */
    external fun nativeLoad(path: String): Long

    /** Returns UTF-8 bytes of the transcript. Samples are 16 kHz mono floats. */
    external fun nativeTranscribe(
        handle: Long,
        samples: FloatArray,
        language: String,
    ): ByteArray

    /** Same as [nativeTranscribe] with the beam size (1 = greedy) and thread count chosen by the caller. */
    external fun nativeTranscribeWith(
        handle: Long,
        samples: FloatArray,
        language: String,
        beamSize: Int,
        threads: Int,
    ): ByteArray

    external fun nativeFree(handle: Long)
}
