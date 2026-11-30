import 'package:flutter/services.dart';

/// Calls the Imaginarium engine through a platform channel (CLAUDE.md, section 4.1).
///
/// The Android side (see game/android-bridge) forwards the call to the engine's JNI hello.
class EngineBridge {
  EngineBridge({MethodChannel? channel})
      : _channel = channel ?? const MethodChannel(_channelName);

  static const String _channelName = 'dev.imaginarium/engine';
  static const String fallbackMessage = 'Engine unavailable on this platform';

  final MethodChannel _channel;

  /// Returns the engine's hello message, or [fallbackMessage] if the engine is missing.
  Future<String> hello() async {
    try {
      final String? message = await _channel.invokeMethod<String>('hello');
      return message ?? fallbackMessage;
    } on MissingPluginException {
      return fallbackMessage;
    } on PlatformException {
      return fallbackMessage;
    }
  }
}
