package dev.imaginarium.spike.llm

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
 * Phase 1 spike, Android. Downloads the pinned Qwen2.5-0.5B-Instruct Q4_K_M model once
 * (about 491 MB, with a notice on screen), checks its sha256, loads it with llama.cpp and
 * answers one Portuguese question. "Medir 3x" asks the same question three times and reports,
 * per run, the generation time and the peak PSS, with the median. Every report names the device.
 */
class LlmSpikeActivity : Activity() {
    private lateinit var status: TextView
    private lateinit var reply: TextView
    private lateinit var downloadButton: Button
    private lateinit var askButton: Button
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
        reply = TextView(this).apply { textSize = TEXT_SP }
        downloadButton =
            Button(this).apply {
                text = "Baixar modelo (491 MB, uma vez)"
                setOnClickListener { downloadModel() }
            }
        askButton =
            Button(this).apply {
                text = "Perguntar ao modelo"
                setOnClickListener { askModel() }
            }
        measureButton =
            Button(this).apply {
                text = "Medir 3x (geração e PSS)"
                setOnClickListener { measure() }
            }
        layout.addView(status)
        layout.addView(downloadButton)
        layout.addView(askButton)
        layout.addView(measureButton)
        layout.addView(reply)
        setContentView(layout)
        refreshState()
    }

    override fun onDestroy() {
        handle?.let { LlmBridge.nativeFree(it) }
        handle = null
        super.onDestroy()
    }

    private fun refreshState() {
        val ready = modelFile.exists() && modelFile.length() == MODEL_BYTES
        status.text = if (ready) "Modelo pronto (${modelFile.name})" else "Modelo ainda não baixado"
        downloadButton.isEnabled = !ready
        askButton.isEnabled = ready
        measureButton.isEnabled = ready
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

    private fun askModel() {
        askButton.isEnabled = false
        measureButton.isEnabled = false
        reply.text = "Pensando..."
        val batteryBefore = batteryPercent()
        Thread {
            val outcome = runCatching { answer() }
            val batteryAfter = batteryPercent()
            runOnUiThread {
                reply.text =
                    outcome.fold(
                        onSuccess = { LlmReport.single(it, batteryBefore, batteryAfter) },
                        onFailure = { "Erro: ${it.message}" },
                    )
                askButton.isEnabled = true
                measureButton.isEnabled = true
            }
        }.start()
    }

    private fun measure() {
        askButton.isEnabled = false
        measureButton.isEnabled = false
        reply.text = "Medindo 3 repetições..."
        val batteryBefore = batteryPercent()
        Thread {
            val outcome = runCatching { (1..REPEATS).map { answer() } }
            val batteryAfter = batteryPercent()
            runOnUiThread {
                reply.text =
                    outcome.fold(
                        onSuccess = { LlmReport.repeats(it, batteryBefore, batteryAfter) },
                        onFailure = { "Erro: ${it.message}" },
                    )
                askButton.isEnabled = true
                measureButton.isEnabled = true
            }
        }.start()
    }

    /** One question: loads the model on first use, then generates while sampling PSS. */
    private fun answer(): Answer {
        var loadMs = 0L
        val current =
            handle ?: run {
                val started = System.nanoTime()
                val loaded = LlmBridge.nativeLoad(modelFile.absolutePath)
                loadMs = (System.nanoTime() - started) / NANOS_PER_MS
                loaded.takeIf { it != 0L }?.also { handle = it } ?: error("modelo não carregou")
            }
        val sampler = PssSampler().start()
        val started = System.nanoTime()
        val bytes =
            try {
                LlmBridge.nativeGenerate(current, PROMPT, MAX_TOKENS)
            } finally {
                sampler.stop()
            }
        val generateMs = (System.nanoTime() - started) / NANOS_PER_MS
        return Answer(String(bytes, Charsets.UTF_8), loadMs, generateMs, sampler.peakKb)
    }

    private fun batteryPercent(): Int {
        val manager = getSystemService(Context.BATTERY_SERVICE) as BatteryManager
        return manager.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    /** One answer with its load time (0 after the first run), generation time and PSS peak. */
    class Answer(
        val text: String,
        val loadMs: Long,
        val generateMs: Long,
        val peakPssKb: Int,
    )

    private companion object {
        const val MODEL_NAME = "qwen2.5-0.5b-instruct-q4_k_m.gguf"
        const val MODEL_REVISION = "9217f5db79a29953eb74d5343926648285ec7e67"
        const val MODEL_URL =
            "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/$MODEL_REVISION/$MODEL_NAME"
        const val MODEL_SHA256 = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
        const val MODEL_BYTES = 491400032L
        const val BUFFER_BYTES = 1 shl 20
        const val PROMPT = "Responda em português: qual é a capital do Brasil?"
        const val MAX_TOKENS = 40
        const val REPEATS = 3
        const val PADDING_DP = 16
        const val TEXT_SP = 16f
        const val NANOS_PER_MS = 1_000_000L
    }
}
