package dev.imaginarium.spike.llm

import android.os.Debug

/**
 * Samples the app's total PSS (kB) on a background thread while work runs, and keeps the peak.
 * Measurement only: it reads the same value as `dumpsys meminfo`, polled about every 50 ms.
 */
class PssSampler(
    private val intervalMs: Long = SAMPLE_MS,
) {
    @Volatile private var running = false

    @Volatile var peakKb: Int = 0
        private set

    private var thread: Thread? = null

    fun start(): PssSampler {
        peakKb = readKb()
        running = true
        thread =
            Thread {
                while (running) {
                    peakKb = maxOf(peakKb, readKb())
                    Thread.sleep(intervalMs)
                }
            }.also { it.start() }
        return this
    }

    /** Stops sampling and returns the peak in kB (includes one last reading). */
    fun stop(): Int {
        running = false
        thread?.join()
        peakKb = maxOf(peakKb, readKb())
        return peakKb
    }

    private fun readKb(): Int {
        val info = Debug.MemoryInfo()
        Debug.getMemoryInfo(info)
        return info.totalPss
    }

    private companion object {
        const val SAMPLE_MS = 50L
    }
}
