package dev.imaginarium.casoaberto

import dev.imaginarium.game.ImaginariumBridge
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine

class MainActivity : FlutterActivity() {
    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        ImaginariumBridge.register(flutterEngine)
    }
}
