package dev.imaginarium.spike.tts

import android.content.res.AssetManager
import java.io.File

/** espeak-ng needs its data on a real folder, so the APK copy is moved out of assets once. */
object EspeakData {
    private const val ASSET_DIR = "espeak-ng-data"
    private const val MARKER_NAME = "espeak-ng-data.ok"

    /** Copies assets/espeak-ng-data to [piperDir]/espeak-ng-data, once. */
    fun ensureCopied(
        assets: AssetManager,
        piperDir: File,
    ) {
        val marker = File(piperDir, MARKER_NAME)
        if (marker.exists()) return
        copyTree(assets, ASSET_DIR, File(piperDir, ASSET_DIR))
        marker.writeText("ok")
    }

    private fun copyTree(
        assets: AssetManager,
        path: String,
        target: File,
    ) {
        val children = assets.list(path).orEmpty()
        if (children.isEmpty()) {
            target.parentFile?.mkdirs()
            assets.open(path).use { input -> target.outputStream().use { input.copyTo(it) } }
            return
        }
        target.mkdirs()
        for (child in children) {
            copyTree(assets, "$path/$child", File(target, child))
        }
    }
}
