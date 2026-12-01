package dev.imaginarium.spike.stt

import android.app.Activity
import android.os.Bundle
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.security.MessageDigest

/**
 * Phase 1 spike, Android. Downloads the pinned multilingual ggml-base model once (about 148 MB,
 * with a notice on screen), checks its sha256, and transcribes a bundled pt-BR clip with
 * whisper.cpp. Timings are device numbers only when run on a phone.
 */
class SttSpikeActivity : Activity() {
    private lateinit var status: TextView
    private lateinit var result: TextView
    private lateinit var downloadButton: Button
    private lateinit var transcribeButton: Button

    private val modelFile: File by lazy { File(filesDir, MODEL_NAME) }
    private var handle: Long? = null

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
                text = "Baixar modelo (148 MB, uma vez)"
                setOnClickListener { downloadModel() }
            }
        transcribeButton =
            Button(this).apply {
                text = "Transcrever o áudio de teste"
                setOnClickListener { transcribe() }
            }
        layout.addView(status)
        layout.addView(downloadButton)
        layout.addView(transcribeButton)
        layout.addView(result)
        setContentView(layout)
        refreshState()
    }

    override fun onDestroy() {
        handle?.let { SttBridge.nativeFree(it) }
        handle = null
        super.onDestroy()
    }

    private fun refreshState() {
        val ready = modelFile.exists() && modelFile.length() == MODEL_BYTES
        status.text = if (ready) "Modelo pronto (${modelFile.name})" else "Modelo ainda não baixado"
        downloadButton.isEnabled = !ready
        transcribeButton.isEnabled = ready
    }

    private fun downloadModel() {
        downloadButton.isEnabled = false
        status.text = "Baixando modelo..."
        Thread {
            val outcome = runCatching { fetchAndVerify() }
            runOnUiThread {
                status.text =
                    outcome.fold(
                        onSuccess = { "Modelo baixado e verificado" },
                        onFailure = { "Falha no download: ${it.message}" },
                    )
                refreshState()
            }
        }.start()
    }

    private fun fetchAndVerify() {
        val connection = URL(MODEL_URL).openConnection() as HttpURLConnection
        connection.instanceFollowRedirects = true
        val partial = File(filesDir, "$MODEL_NAME.part")
        connection.inputStream.use { input -> partial.outputStream().use { input.copyTo(it) } }
        val digest = MessageDigest.getInstance("SHA-256")
        partial.inputStream().use { input ->
            val buffer = ByteArray(BUFFER_BYTES)
            while (true) {
                val read = input.read(buffer)
                if (read < 0) break
                digest.update(buffer, 0, read)
            }
        }
        val hex = digest.digest().joinToString("") { "%02x".format(it) }
        check(hex == MODEL_SHA256) { "sha256 diferente do esperado" }
        check(partial.renameTo(modelFile)) { "não foi possível salvar o modelo" }
    }

    private fun transcribe() {
        transcribeButton.isEnabled = false
        result.text = "Transcrevendo..."
        Thread {
            val started = System.nanoTime()
            val outcome = runCatching { transcribeClip() }
            val elapsedMs = (System.nanoTime() - started) / NANOS_PER_MS
            runOnUiThread {
                result.text =
                    outcome.fold(
                        onSuccess = { "$it\n\n[tempo total: $elapsedMs ms, aparelho]" },
                        onFailure = { "Erro: ${it.message}" },
                    )
                transcribeButton.isEnabled = true
            }
        }.start()
    }

    private fun transcribeClip(): String {
        val current =
            handle ?: SttBridge.nativeLoad(modelFile.absolutePath).takeIf { it != 0L }
                ?: error("modelo não carregou")
        handle = current
        val samples = readWavAsset("ref_pt_01.wav")
        return String(SttBridge.nativeTranscribe(current, samples, "pt"), Charsets.UTF_8)
    }

    /** Reads a 16-bit PCM mono WAV from assets and returns it as floats in [-1, 1]. */
    private fun readWavAsset(name: String): FloatArray {
        val bytes = assets.open(name).use { it.readBytes() }
        val buffer = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
        val dataOffset = findDataChunk(bytes)
        check(dataOffset > 0) { "WAV sem bloco data" }
        buffer.position(dataOffset)
        val count = (bytes.size - dataOffset) / BYTES_PER_SAMPLE
        return FloatArray(count) { buffer.short.toFloat() / PCM_SCALE }
    }

    private fun findDataChunk(bytes: ByteArray): Int {
        var pos = RIFF_HEADER_BYTES
        while (pos + CHUNK_HEADER_BYTES <= bytes.size) {
            val id = String(bytes, pos, ID_BYTES, Charsets.US_ASCII)
            val size = ByteBuffer.wrap(bytes, pos + ID_BYTES, SIZE_BYTES).order(ByteOrder.LITTLE_ENDIAN).int
            if (id == "data") return pos + CHUNK_HEADER_BYTES
            pos += CHUNK_HEADER_BYTES + size
        }
        return -1
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    private companion object {
        const val MODEL_NAME = "ggml-base.bin"
        const val MODEL_URL = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin"
        const val MODEL_SHA256 = "60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe"
        const val MODEL_BYTES = 147951465L
        const val BUFFER_BYTES = 1 shl 20
        const val RIFF_HEADER_BYTES = 12
        const val CHUNK_HEADER_BYTES = 8
        const val ID_BYTES = 4
        const val SIZE_BYTES = 4
        const val BYTES_PER_SAMPLE = 2
        const val PCM_SCALE = 32768f
        const val PADDING_DP = 16
        const val TEXT_SP = 16f
        const val NANOS_PER_MS = 1_000_000L
    }
}
