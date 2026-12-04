package dev.imaginarium.spike.stt

import android.app.Activity
import android.content.Context
import android.os.BatteryManager
import android.os.Bundle
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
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
    private lateinit var q5Button: Button
    private lateinit var measureButton: Button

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
        q5Button =
            Button(this).apply {
                text = "Baixar modelos q5_1 (base 60 MB, tiny 32 MB)"
                setOnClickListener {
                    isEnabled = false
                    status.text = "Baixando modelo q5_1..."
                    Thread {
                        val outcome = runCatching { SttTuning.fetchQuantized(this@SttSpikeActivity.filesDir) }
                        this@SttSpikeActivity.runOnUiThread {
                            status.text =
                                outcome.fold(
                                    onSuccess = { "Modelos q5_1 verificados" },
                                    onFailure = { "Falha: ${it.message}" },
                                )
                            refreshState()
                        }
                    }.start()
                }
            }
        measureButton =
            Button(this).apply {
                text = "Medir 6 configurações (3x cada)"
                setOnClickListener {
                    isEnabled = false
                    transcribeButton.isEnabled = false
                    result.text = "Medindo... (cerca de 2 minutos, não feche o app)"
                    Thread {
                        val outcome = runCatching { SttTuning.runAll(this@SttSpikeActivity) }
                        this@SttSpikeActivity.runOnUiThread {
                            result.text = outcome.fold(onSuccess = { it }, onFailure = { "Erro: ${it.message}" })
                            refreshState()
                        }
                    }.start()
                }
            }
        listOf(status, downloadButton, q5Button, transcribeButton, measureButton, result).forEach(layout::addView)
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
        val quantReady = SttTuning.quantReady(filesDir)
        q5Button.isEnabled = !quantReady
        measureButton.isEnabled = ready && quantReady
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
        val batteryBefore = batteryPercent()
        Thread {
            val outcome = runCatching { transcribeClip() }
            val batteryAfter = batteryPercent()
            runOnUiThread {
                result.text =
                    outcome.fold(
                        onSuccess = { report(it, batteryBefore, batteryAfter) },
                        onFailure = { "Erro: ${it.message}" },
                    )
                transcribeButton.isEnabled = true
            }
        }.start()
    }

    private fun report(
        run: Run,
        batteryBefore: Int,
        batteryAfter: Int,
    ): String =
        "${run.text}\n\n" +
            "[carga do modelo: ${run.loadMs} ms (0 = já carregado)]\n" +
            "[transcrição: ${run.transcribeMs} ms]\n" +
            "[bateria: $batteryBefore% -> $batteryAfter%, aparelho]"

    private fun transcribeClip(): Run {
        var loadMs = 0L
        val current =
            handle ?: run {
                val started = System.nanoTime()
                val loaded = SttBridge.nativeLoad(modelFile.absolutePath)
                loadMs = (System.nanoTime() - started) / NANOS_PER_MS
                loaded.takeIf { it != 0L }?.also { handle = it } ?: error("modelo não carregou")
            }
        val samples = WavReader.readPcm16Asset(assets, "ref_pt_01.wav")
        val started = System.nanoTime()
        val text = String(SttBridge.nativeTranscribe(current, samples, "pt"), Charsets.UTF_8)
        val transcribeMs = (System.nanoTime() - started) / NANOS_PER_MS
        return Run(text, loadMs, transcribeMs)
    }

    private fun batteryPercent(): Int {
        val manager = getSystemService(Context.BATTERY_SERVICE) as BatteryManager
        return manager.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    private data class Run(
        val text: String,
        val loadMs: Long,
        val transcribeMs: Long,
    )

    private companion object {
        const val MODEL_NAME = "ggml-base.bin"
        const val MODEL_URL = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin"
        const val MODEL_SHA256 = "60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe"
        const val MODEL_BYTES = 147951465L
        const val BUFFER_BYTES = 1 shl 20
        const val PADDING_DP = 16
        const val TEXT_SP = 16f
        const val NANOS_PER_MS = 1_000_000L
    }
}
