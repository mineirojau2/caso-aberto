package dev.imaginarium.engine

/** Thin JNI boundary. Keep it small and tested (CLAUDE.md, section 10). */
internal object NativeHello {
    init {
        System.loadLibrary("imaginarium")
    }

    external fun helloFromNative(): String
}

/** Public Phase 0 entry point. Returns the message from the C++ side. */
object Imaginarium {
    const val VERSION = "0.1.0"

    fun hello(): String = NativeHello.helloFromNative()
}
