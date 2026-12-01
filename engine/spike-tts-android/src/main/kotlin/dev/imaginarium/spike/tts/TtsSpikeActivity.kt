package dev.imaginarium.spike.tts

import android.app.Activity
import android.content.Context
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioTrack
import android.os.BatteryManager
import android.os.Bundle
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import java.io.File
import java.util.concurrent.Executors

/**
 * Phase 1 spike, Android: Piper TTS with the pt_BR cadu (medium) voice. INTERNAL USE ONLY.
 *
 * The first tap downloads the voice (about 63 MB, sha256-checked). The espeak-ng data ships in
 * the APK and is copied to app storage once. "Falar" synthesizes one sentence and plays it.
 * "Medir 3x" runs the two-sentence text three times and reports, per run, the time to the first
 * audio chunk, the total time, and the peak PSS, with medians. Every report names the device.
 */
class TtsSpikeActivity : Activity() {
    private lateinit var status: TextView
    private lateinit var result: TextView
    private lateinit var downloadButton: Button
    private lateinit var speakButton: Button
    private lateinit var measureButton: Button

    private val piperDir: File by lazy { File(filesDir, "piper") }
    private val modelFile: File by lazy { File(piperDir, VoiceFiles.MODEL_NAME) }
    private val configFile: File by lazy { File(piperDir, VoiceFiles.CONFIG_NAME) }

    // One thread for all native calls: a piper synthesizer is not safe for concurrent use.
    private val worker = Executors.newSingleThreadExecutor()
    private var handle: Long = 0L
    private var track: AudioTrack? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val pad = dp(PADDING_DP)
        val layout =
            LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL
                setPadding(pad, pad, pad, pad)
            }
        status = TextView(this).apply { textSize = TEXT_SP }
        result = TextView(this).apply { textSize = TEXT_SP }
        downloadButton =
            Button(this).apply {
                text = "Baixar voz (63 MB, uma vez)"
                setOnClickListener { downloadVoice() }
            }
        speakButton =
            Button(this).apply {
                text = "Falar frase de teste"
                setOnClickListener { speak() }
            }
        measureButton =
            Button(this).apply {
                text = "Medir 3x (primeiro trecho e PSS)"
                setOnClickListener { measure() }
            }
        layout.addView(
            TextView(this).apply {
                text = "USO INTERNO. Piper e espeak-ng são GPL-3.0. Não distribuir o APK."
                textSize = TEXT_SP
            },
        )
        layout.addView(status)
        layout.addView(downloadButton)
        layout.addView(speakButton)
        layout.addView(measureButton)
        layout.addView(result)
        setContentView(layout)
        refreshState()
    }

    override fun onDestroy() {
        worker.execute {
            if (handle != 0L) {
                TtsBridge.nativeFree(handle)
                handle = 0L
            }
        }
        worker.shutdown()
        track?.release()
        super.onDestroy()
    }

    private fun refreshState() {
        val ready = modelFile.exists() && configFile.exists()
        status.text = if (ready) "Voz pronta (${modelFile.name})" else "Voz ainda não baixada"
        downloadButton.isEnabled = !ready
        speakButton.isEnabled = ready
        measureButton.isEnabled = ready
    }

    private fun downloadVoice() {
        downloadButton.isEnabled = false
        status.text = "Baixando voz..."
        worker.execute {
            val outcome = runCatching { VoiceFiles.fetchAll(piperDir) }
            runOnUiThread {
                status.text =
                    outcome.fold(
                        onSuccess = { "Voz baixada e verificada" },
                        onFailure = { "Falha no download: ${it.message}" },
                    )
                refreshState()
            }
        }
    }

    private fun speak() {
        speakButton.isEnabled = false
        result.text = "Sintetizando..."
        val batteryBefore = batteryPercent()
        worker.execute {
            val outcome = runCatching { synthesize(PHRASE) }
            val batteryAfter = batteryPercent()
            runOnUiThread {
                result.text =
                    outcome.fold(
                        onSuccess = { TtsReport.single(PHRASE, it, batteryBefore, batteryAfter) },
                        onFailure = { "Erro: ${it.message}" },
                    )
                speakButton.isEnabled = true
            }
            outcome.getOrNull()?.let { play(it) }
        }
    }

    private fun measure() {
        measureButton.isEnabled = false
        speakButton.isEnabled = false
        result.text = "Medindo 3 repetições..."
        val batteryBefore = batteryPercent()
        worker.execute {
            val outcome = runCatching { (1..REPEATS).map { synthesize(PHRASE_TWO_SENTENCES) } }
            val batteryAfter = batteryPercent()
            runOnUiThread {
                result.text =
                    outcome.fold(
                        onSuccess = {
                            TtsReport.repeats(PHRASE_TWO_SENTENCES, it, batteryBefore, batteryAfter)
                        },
                        onFailure = { "Erro: ${it.message}" },
                    )
                measureButton.isEnabled = true
                speakButton.isEnabled = true
            }
        }
    }

    /** Synthesizes [text] once and returns the audio, the timing and the PSS peak. */
    private fun synthesize(text: String): Synthesis {
        var loadMs = 0L
        if (handle == 0L) {
            val started = System.nanoTime()
            handle = TtsBridge.nativeCreate(modelFile.absolutePath, configFile.absolutePath, piperDir.absolutePath)
            loadMs = (System.nanoTime() - started) / NANOS_PER_MS
            check(handle != 0L) { "piper_create falhou (veja o log CasoTtsSpike)" }
        }
        val sampler = PssSampler().start()
        val samples =
            try {
                TtsBridge.nativeSynthesize(handle, text) ?: error("síntese falhou (veja o log CasoTtsSpike)")
            } finally {
                sampler.stop()
            }
        val timing = TtsBridge.nativeLastTiming(handle)
        val measured =
            Synthesis.Timing(
                firstChunkMs = timing[0] / US_PER_MS,
                totalMs = timing[1] / US_PER_MS,
                chunks = timing[2].toInt(),
                peakPssKb = sampler.peakKb,
            )
        return Synthesis(samples, TtsBridge.nativeSampleRate(handle), loadMs, measured)
    }

    private fun play(synthesis: Synthesis) {
        if (synthesis.samples.isEmpty() || synthesis.rate <= 0) return
        track?.release()
        val audio =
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
                        .setSampleRate(synthesis.rate)
                        .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                        .build(),
                ).setBufferSizeInBytes(synthesis.samples.size * FLOAT_BYTES)
                .setTransferMode(AudioTrack.MODE_STATIC)
                .build()
        audio.write(synthesis.samples, 0, synthesis.samples.size, AudioTrack.WRITE_BLOCKING)
        audio.play()
        track = audio
    }

    private fun batteryPercent(): Int {
        val manager = getSystemService(Context.BATTERY_SERVICE) as BatteryManager
        return manager.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    private companion object {
        const val PHRASE = "Olá, este é um teste do Piper no Android."
        const val PHRASE_TWO_SENTENCES =
            "Olá, este é um teste. Agora a segunda frase chega. E a terceira fecha o texto."
        const val REPEATS = 3
        const val FLOAT_BYTES = 4
        const val PADDING_DP = 16
        const val TEXT_SP = 16f
        const val NANOS_PER_MS = 1_000_000L
        const val US_PER_MS = 1_000.0
    }
}
