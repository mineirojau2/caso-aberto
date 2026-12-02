package dev.imaginarium.casoaberto

import dev.imaginarium.game.ImaginariumBridge
import dev.imaginarium.game.GameHostApi
import dev.imaginarium.game.NativeGameHost
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine

class MainActivity : FlutterActivity() {
    private var gameHost: NativeGameHost? = null

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        ImaginariumBridge.register(flutterEngine)
        // The game's engine (Pigeon channel): dialogue-core, Boca when the model is on the phone.
        val host = NativeGameHost(applicationContext)
        GameHostApi.setUp(flutterEngine.dartExecutor.binaryMessenger, host)
        gameHost = host
    }

    override fun onDestroy() {
        gameHost?.close()
        gameHost = null
        super.onDestroy()
    }
}
