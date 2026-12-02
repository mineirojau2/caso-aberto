import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:caso_aberto/engine_bridge.dart';
import 'package:caso_aberto/app/app.dart';
import 'package:caso_aberto/app/app_settings.dart';
import 'package:caso_aberto/engine/scripted_game_engine.dart';

void main() {
  const MethodChannel channel = MethodChannel('dev.imaginarium/engine');

  setUp(() {
    TestWidgetsFlutterBinding.ensureInitialized();
  });

  tearDown(() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, null);
  });

  test('returns the engine message from the channel', () async {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (MethodCall call) async {
          expect(call.method, 'hello');
          return 'Imaginarium native OK';
        });

    expect(await EngineBridge().hello(), 'Imaginarium native OK');
  });

  test('falls back when the engine is missing', () async {
    expect(await EngineBridge().hello(), EngineBridge.fallbackMessage);
  });

  testWidgets('settings show the engine message', (WidgetTester tester) async {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(
          channel,
          (MethodCall call) async => 'Imaginarium native OK',
        );

    await tester.pumpWidget(
      CasoApp(
        engine: ScriptedGameEngine(latency: Duration.zero),
        settings: AppSettings(onboarded: true),
      ),
    );
    await tester.pumpAndSettle();
    // The engine message is shown in Settings > Device, not on the home screen.
    await tester.tap(find.byTooltip('Configurações'));
    await tester.pumpAndSettle();

    await tester.scrollUntilVisible(find.text('Imaginarium native OK'), 200);
    expect(find.text('Imaginarium native OK'), findsOneWidget);
  });
}
