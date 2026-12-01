package dev.imaginarium.spike.stt

import android.content.Context
import android.os.Process
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest

/**
 * Configuration test for the whisper spike. Runs the bundled test clip under several decoding settings
 * and model files. Each configuration runs REPEATS times. The first configuration is the reference:
 * the other transcripts are compared with its text. Besides wall time, the process CPU time is
 * recorded, so the report shows how many cores were busy and how much CPU each second of speech took.
 */
object SttTuning {
    private const val F16 = "ggml-base.bin"
    private const val BASE_Q5 = "ggml-base-q5_1.bin"
    private const val TINY_Q5 = "ggml-tiny-q5_1.bin"
    private const val BUFFER_BYTES = 1 shl 20
    private const val REPEATS = 3
    private const val BEAM = 5
    private const val GREEDY = 1
    private const val THREADS = 4
    private const val FEW_THREADS = 2
    private const val BASE_Q5_BYTES = 59_707_625L
    private const val TINY_Q5_BYTES = 32_152_673L
    private const val NANOS_PER_MS = 1_000_000L
    private const val SAMPLE_RATE = 16_000.0

    private data class Quantized(
        val name: String,
        val url: String,
        val sha256: String,
        val bytes: Long,
    )

    private val quantized =
        listOf(
            Quantized(
                BASE_Q5,
                "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base-q5_1.bin",
                "422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898",
                BASE_Q5_BYTES,
            ),
            Quantized(
                TINY_Q5,
                "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-tiny-q5_1.bin",
                "818710568da3ca15689e31a743197b520007872ff9576237bda97bd1b469c3d7",
                TINY_Q5_BYTES,
            ),
        )

    private data class Config(
        val label: String,
        val model: String,
        val beam: Int,
        val threads: Int,
    )

    private val configs =
        listOf(
            Config("base f16, beam 5, 4 threads (atual)", F16, BEAM, THREADS),
            Config("base f16, greedy, 4 threads", F16, GREEDY, THREADS),
            Config("base f16, greedy, 2 threads", F16, GREEDY, FEW_THREADS),
            Config("base q5_1, beam 5, 4 threads", BASE_Q5, BEAM, THREADS),
            Config("base q5_1, greedy, 4 threads", BASE_Q5, GREEDY, THREADS),
            Config("tiny q5_1, beam 5, 4 threads", TINY_Q5, BEAM, THREADS),
        )

    /** True when both quantized models are on the device with the expected sizes. */
    fun quantReady(dir: File): Boolean =
        quantized.all { model ->
            val file = File(dir, model.name)
            file.exists() && file.length() == model.bytes
        }

    /** Downloads every quantized model that is not on the device yet. Each file is checked by sha256. */
    fun fetchQuantized(dir: File) {
        for (model in quantized) {
            val target = File(dir, model.name)
            if (target.exists() && target.length() == model.bytes) continue
            val partial = File(dir, "${model.name}.part")
            val connection = URL(model.url).openConnection() as HttpURLConnection
            connection.instanceFollowRedirects = true
            connection.inputStream.use { input -> partial.outputStream().use { input.copyTo(it) } }
            check(sha256Hex(partial) == model.sha256) { "sha256 diferente do esperado (${model.name})" }
            check(partial.renameTo(target)) { "não foi possível salvar ${model.name}" }
        }
    }

    /** Loads the models, runs every configuration, frees the models, and returns the report text. */
    fun runAll(context: Context): String {
        val dir = context.filesDir
        val samples = WavReader.readPcm16Asset(context.assets, "ref_pt_01.wav")
        val handles = HashMap<String, Long>()
        try {
            for (name in listOf(F16, BASE_Q5, TINY_Q5)) {
                handles[name] = load(File(dir, name))
            }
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
        handles: Map<String, Long>,
        samples: FloatArray,
    ): String {
        val speechSeconds = samples.size / SAMPLE_RATE
        val blocks = mutableListOf<String>()
        var reference: String? = null
        for (config in configs) {
            val handle = handles.getValue(config.model)
            val wall = mutableListOf<Long>()
            val cpu = mutableListOf<Long>()
            var text = ""
            repeat(REPEATS) {
                val wallStart = System.nanoTime()
                val cpuStart = Process.getElapsedCpuTime()
                val bytes = SttBridge.nativeTranscribeWith(handle, samples, "pt", config.beam, config.threads)
                cpu += Process.getElapsedCpuTime() - cpuStart
                wall += (System.nanoTime() - wallStart) / NANOS_PER_MS
                text = String(bytes, Charsets.UTF_8).trim()
            }
            val baseline = reference ?: text.also { reference = it }
            val verdict = if (text == baseline) "igual à referência" else "DIFERENTE da referência"
            val medianWall = wall.sorted()[wall.size / 2]
            val medianCpu = cpu.sorted()[cpu.size / 2]
            val cores = if (medianWall > 0) medianCpu.toDouble() / medianWall else 0.0
            val cpuPerSpeech = medianCpu / speechSeconds
            blocks +=
                "${config.label}\n" +
                "mediana $medianWall ms (${wall.joinToString(", ")}); " +
                "$verdict\n" +
                "CPU médio ${"%.1f".format(cores)} núcleos; " +
                "CPU ${"%.0f".format(cpuPerSpeech)} ms por segundo de fala\n" +
                "\"$text\""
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
