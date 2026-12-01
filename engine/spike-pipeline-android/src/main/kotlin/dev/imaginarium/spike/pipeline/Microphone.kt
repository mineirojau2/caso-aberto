package dev.imaginarium.spike.pipeline

import android.annotation.SuppressLint
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import kotlin.math.max

/** Records mono 16 kHz speech for a fixed time. Needs RECORD_AUDIO, granted by the caller. */
object Microphone {
    private const val RATE = 16_000
    private const val PCM_SCALE = 32_768f

    @SuppressLint("MissingPermission")
    fun recordSeconds(seconds: Int): FloatArray {
        val minBuffer = AudioRecord.getMinBufferSize(RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT)
        val recorder =
            AudioRecord(
                MediaRecorder.AudioSource.MIC,
                RATE,
                AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT,
                max(minBuffer, RATE * 2),
            )
        val pcm = ShortArray(RATE * seconds)
        try {
            recorder.startRecording()
            var read = 0
            while (read < pcm.size) {
                val count = recorder.read(pcm, read, pcm.size - read)
                if (count <= 0) break
                read += count
            }
            return FloatArray(read) { pcm[it] / PCM_SCALE }
        } finally {
            recorder.stop()
            recorder.release()
        }
    }
}
