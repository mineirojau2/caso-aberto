package dev.imaginarium.spike.tts

import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest

/**
 * Downloads the pinned pt_BR cadu (medium) Piper voice and checks each file's sha256.
 * The voice is CC0 per its MODEL_CARD; see docs/third_party.md.
 */
object VoiceFiles {
    const val MODEL_NAME = "pt_BR-cadu-medium.onnx"
    const val CONFIG_NAME = "pt_BR-cadu-medium.onnx.json"

    private const val REVISION = "a2a2ad2739cb8a08e4fca97d6d08cd635d8333b7"
    private const val BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/$REVISION/pt/pt_BR/cadu/medium"
    private const val MODEL_URL = "$BASE/$MODEL_NAME"
    private const val CONFIG_URL = "$BASE/$CONFIG_NAME"
    private const val MODEL_SHA256 = "d5a662e3f606d5a49dd29ba9ce90c304ae45dd9543f8b0c773bcb0de282499de"
    private const val CONFIG_SHA256 = "28c27ae86debf5e304176c5be533bbb3a483e456f42272eeb7dbfede48dae741"
    private const val BUFFER_BYTES = 1 shl 20

    fun fetchAll(dir: File) {
        dir.mkdirs()
        fetchTo(MODEL_URL, File(dir, MODEL_NAME), MODEL_SHA256)
        fetchTo(CONFIG_URL, File(dir, CONFIG_NAME), CONFIG_SHA256)
    }

    private fun fetchTo(
        url: String,
        target: File,
        expectedSha256: String,
    ) {
        val connection = URL(url).openConnection() as HttpURLConnection
        connection.instanceFollowRedirects = true
        val partial = File(target.parentFile, "${target.name}.part")
        connection.inputStream.use { input -> partial.outputStream().use { input.copyTo(it) } }
        check(sha256Hex(partial) == expectedSha256) { "sha256 diferente do esperado (${target.name})" }
        check(partial.renameTo(target)) { "não foi possível salvar ${target.name}" }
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
