package dev.imaginarium.game

import dev.imaginarium.engine.Imaginarium
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

/**
 * Copy into android/app/src/main/kotlin/dev/imaginarium/game/ after `flutter create`.
 * Then call ImaginariumBridge.register(flutterEngine) from MainActivity.configureFlutterEngine.
 */
object ImaginariumBridge {
    private const val CHANNEL = "dev.imaginarium/engine"

    fun register(flutterEngine: FlutterEngine) {
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, CHANNEL)
            .setMethodCallHandler { call, result ->
                if (call.method == "hello") {
                    result.success(Imaginarium.hello())
                } else {
                    result.notImplemented()
                }
            }
    }
}
