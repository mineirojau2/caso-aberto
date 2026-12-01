package dev.imaginarium.spike.stt

import android.content.Context
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest

/**
 * Configuration test for the whisper spike. Runs the bundled test clip under several decoding settings,
 * with the current f16 base model and the q5_1 quantized base model. Each configuration runs REPEATS times.
 * The first configuration is the reference: the other transcripts are compared with its text.
 */
object SttTuning {
    private const val F16_NAME = "ggml-base.bin"
    private const val QUANT_NAME = "ggml-base-q5_1.bin"
    private const val QUANT_URL = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base-q5_1.bin"
    private const val QUANT_SHA256 = "422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898"
    private const val QUANT_BYTES = 59707625L
    private const val BUFFER_BYTES = 1 shl 20
    private const val REPEATS = 3
    private const val NANOS_PER_MS = 1_000_000L

    private data class Config(
        val label: String,
        val quantized: Boolean,
        val beam: Int,
        val threads: Int,
    )

    private val configs =
        listOf(
            Config("f16, beam 5, 4 threads (atual)", quantized = false, beam = 5, threads = 4),
            Config("f16, greedy, 4 threads", quantized = false, beam = 1, threads = 4),
            Config("f16, greedy, 2 threads", quantized = false, beam = 1, threads = 2),
            Config("q5_1, beam 5, 4 threads", quantized = true, beam = 5, threads = 4),
            Config("q5_1, greedy, 4 threads", quantized = true, beam = 1, threads = 4),
        )

    fun quantReady(dir: File): Boolean = File(dir, QUANT_NAME).let { it.exists() && it.length() == QUANT_BYTES }

    /** Downloads the q5_1 model to the app storage and checks its sha256 before keeping it. */
    fun fetchQuantized(dir: File) {
        val target = File(dir, QUANT_NAME)
        val partial = File(dir, "$QUANT_NAME.part")
        val connection = URL(QUANT_URL).openConnection() as HttpURLConnection
        connection.instanceFollowRedirects = true
        connection.inputStream.use { input -> partial.outputStream().use { input.copyTo(it) } }
        check(sha256Hex(partial) == QUANT_SHA256) { "sha256 diferente do esperado (q5_1)" }
        check(partial.renameTo(target)) { "não foi possível salvar o modelo q5_1" }
    }

    /** Loads both models, runs every configuration, frees the models, and returns the report text. */
    fun runAll(context: Context): String {
        val dir = context.filesDir
        val samples = WavReader.readPcm16Asset(context.assets, "ref_pt_01.wav")
        val handles = HashMap<Boolean, Long>()
        try {
            handles[false] = load(File(dir, F16_NAME))
            handles[true] = load(File(dir, QUANT_NAME))
            return measure(handles, samples)
        } finally {
            handles.values.forEach { SttBridge.nativeFree(it) }
        }
    }

    private fun load(file: File): Long {
        val handle = SttBridge.nativeLoad(file.absolutePath)
        check(handle != 0L) { "modelo ${file.name} não carregou" }
        return handle
    }

    private fun measure(
        handles: Map<Boolean, Long>,
        samples: FloatArray,
    ): String {
        val blocks = mutableListOf<String>()
        var reference: String? = null
        for (config in configs) {
            val handle = handles.getValue(config.quantized)
            val times = mutableListOf<Long>()
            var text = ""
            repeat(REPEATS) {
                val started = System.nanoTime()
                val bytes = SttBridge.nativeTranscribeWith(handle, samples, "pt", config.beam, config.threads)
                text = String(bytes, Charsets.UTF_8).trim()
                times += (System.nanoTime() - started) / NANOS_PER_MS
            }
            val baseline = reference ?: text.also { reference = it }
            val verdict = if (text == baseline) "igual à referência" else "DIFERENTE da referência"
            val median = times.sorted()[times.size / 2]
            blocks += "${config.label}\nmediana $median ms (${times.joinToString(", ")}); $verdict\n\"$text\""
        }
        return blocks.joinToString("\n\n")
    }

    private fun sha256Hex(file: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { input ->
            val buffer = ByteArray(BUFFER_BYTES)
            while (true) {
                val read = input.read(buffer)
                if (read < 0) break
                digest.update(buffer, 0, read)
            }
        }
        return digest.digest().joinToString("") { "%02x".format(it) }
    }
}
