import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:caso_aberto/engine_bridge.dart';
import 'package:caso_aberto/main.dart';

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

  testWidgets('home screen shows the engine message', (WidgetTester tester) async {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (MethodCall call) async => 'Imaginarium native OK');

    await tester.pumpWidget(const CasoAbertoApp());
    await tester.pumpAndSettle();

    expect(find.text('Imaginarium native OK'), findsOneWidget);
  });
}
