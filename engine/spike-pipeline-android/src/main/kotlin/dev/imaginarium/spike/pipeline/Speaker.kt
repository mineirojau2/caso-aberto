package dev.imaginarium.spike.pipeline

import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioTrack

/** Plays mono float samples once. The caller keeps the track and releases it later. */
object Speaker {
    private const val FLOAT_BYTES = 4

    fun play(
        samples: FloatArray,
        rate: Int,
    ): AudioTrack? {
        if (samples.isEmpty() || rate <= 0) return null
        val track =
            AudioTrack
                .Builder()
                .setAudioAttributes(
                    AudioAttributes
                        .Builder()
                        .setUsage(AudioAttributes.USAGE_MEDIA)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                        .build(),
                ).setAudioFormat(
                    AudioFormat
                        .Builder()
                        .setEncoding(AudioFormat.ENCODING_PCM_FLOAT)
                        .setSampleRate(rate)
                        .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                        .build(),
                ).setBufferSizeInBytes(samples.size * FLOAT_BYTES)
                .setTransferMode(AudioTrack.MODE_STATIC)
                .build()
        track.write(samples, 0, samples.size, AudioTrack.WRITE_BLOCKING)
        track.play()
        return track
    }
}
