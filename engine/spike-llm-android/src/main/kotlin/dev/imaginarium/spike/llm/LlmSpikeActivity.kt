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
 * answers one Portuguese question. The answer stops at the end of the first sentence.
 * The screen shows load time, generation time and battery before and after each question.
 */
class LlmSpikeActivity : Activity() {
    private lateinit var status: TextView
    private lateinit var reply: TextView
    private lateinit var downloadButton: Button
    private lateinit var askButton: Button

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
        layout.addView(status)
        layout.addView(downloadButton)
        layout.addView(askButton)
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
        reply.text = "Pensando..."
        val batteryBefore = batteryPercent()
        Thread {
            val outcome = runCatching { answer() }
            val batteryAfter = batteryPercent()
            runOnUiThread {
                reply.text =
                    outcome.fold(
                        onSuccess = { report(it, batteryBefore, batteryAfter) },
                        onFailure = { "Erro: ${it.message}" },
                    )
                askButton.isEnabled = true
            }
        }.start()
    }

    private fun report(
        answer: Answer,
        batteryBefore: Int,
        batteryAfter: Int,
    ): String =
        "${answer.text}\n\n" +
            "[carga do modelo: ${answer.loadMs} ms (0 = já carregado)]\n" +
            "[geração: ${answer.generateMs} ms]\n" +
            "[bateria: $batteryBefore% -> $batteryAfter%, aparelho]"

    private fun answer(): Answer {
        var loadMs = 0L
        val current =
            handle ?: run {
                val started = System.nanoTime()
                val loaded = LlmBridge.nativeLoad(modelFile.absolutePath)
                loadMs = (System.nanoTime() - started) / NANOS_PER_MS
                loaded.takeIf { it != 0L }?.also { handle = it } ?: error("modelo não carregou")
            }
        val started = System.nanoTime()
        val bytes = LlmBridge.nativeGenerate(current, PROMPT, MAX_TOKENS)
        val generateMs = (System.nanoTime() - started) / NANOS_PER_MS
        return Answer(String(bytes, Charsets.UTF_8), loadMs, generateMs)
    }

    private fun batteryPercent(): Int {
        val manager = getSystemService(Context.BATTERY_SERVICE) as BatteryManager
        return manager.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    private data class Answer(
        val text: String,
        val loadMs: Long,
        val generateMs: Long,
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
        const val PADDING_DP = 16
        const val TEXT_SP = 16f
        const val NANOS_PER_MS = 1_000_000L
    }
}
