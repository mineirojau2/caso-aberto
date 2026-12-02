import 'package:caso_aberto/app/app.dart';
import 'package:caso_aberto/app/app_settings.dart';
import 'package:caso_aberto/engine/scripted_game_engine.dart';
import 'package:flutter_test/flutter_test.dart';

/// Pumps the whole app with a zero-latency scripted engine.
Future<void> pumpApp(
  WidgetTester tester, {
  ScriptedGameEngine? engine,
  AppSettings? settings,
}) async {
  await tester.pumpWidget(
    CasoApp(
      engine: engine ?? ScriptedGameEngine(latency: Duration.zero),
      settings: settings ?? AppSettings(onboarded: true),
    ),
  );
  await tester.pumpAndSettle();
}

/// Scrolls the nearest scrollable until [finder] is visible, then taps it.
Future<void> tapText(WidgetTester tester, String text) async {
  final finder = find.text(text).first;
  await tester.scrollUntilVisible(finder, 200);
  await tester.tap(finder);
  await tester.pumpAndSettle();
}
