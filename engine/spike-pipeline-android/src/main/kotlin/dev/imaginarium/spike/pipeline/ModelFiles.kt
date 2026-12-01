package dev.imaginarium.spike.pipeline

import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest

/** Pinned model files of the pipeline: the same revisions and sha256 as the three spikes. */
object ModelFiles {
    const val LLM_NAME = "qwen2.5-0.5b-instruct-q4_k_m.gguf"
    const val LLM_REVISION = "9217f5db79a29953eb74d5343926648285ec7e67"
    const val LLM_URL = "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/$LLM_REVISION/$LLM_NAME"
    const val LLM_SHA256 = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
    const val LLM_BYTES = 491400032L

    const val STT_NAME = "ggml-base.bin"
    const val STT_URL = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin"
    const val STT_SHA256 = "60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe"
    const val STT_BYTES = 147951465L

    private const val BUFFER_BYTES = 1 shl 20

    /** Downloads [url] to [target] through a .part file and checks its sha256 before keeping it. */
    fun fetch(
        url: String,
        target: File,
        sha256: String,
    ) {
        target.parentFile?.mkdirs()
        val connection = URL(url).openConnection() as HttpURLConnection
        connection.instanceFollowRedirects = true
        val partial = File(target.parentFile, "${target.name}.part")
        connection.inputStream.use { input -> partial.outputStream().use { input.copyTo(it) } }
        check(sha256Hex(partial) == sha256) { "sha256 diferente do esperado (${target.name})" }
        check(partial.renameTo(target)) { "não foi possível salvar ${target.name}" }
    }

    fun ready(
        file: File,
        bytes: Long,
    ): Boolean = file.exists() && file.length() == bytes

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
