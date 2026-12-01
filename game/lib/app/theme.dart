// TEMPORARY: silences deprecated_member_use for this file only. The analyzer suggests
// package:material_ui, whose license is not yet recorded (CLAUDE.md, rule 4). Remove this
// line and switch the import once the license is recorded in docs/third_party.md.
// ignore_for_file: deprecated_member_use

import 'package:flutter/material.dart';

/// Dark, low-glare mystery palette. Text pairs meet WCAG AA contrast (4.5:1).
ThemeData casoTheme(Brightness brightness) {
  final dark = brightness == Brightness.dark;
  final scheme =
      ColorScheme.fromSeed(
        seedColor: const Color(0xFFB99A3E),
        brightness: brightness,
      ).copyWith(
        surface: dark ? const Color(0xFF15171D) : const Color(0xFFF7F4EC),
        onSurface: dark ? const Color(0xFFF2EFE6) : const Color(0xFF1B1A17),
        primary: dark ? const Color(0xFFE2C77A) : const Color(0xFF6B5317),
        onPrimary: dark ? const Color(0xFF1B1706) : const Color(0xFFFFFFFF),
      );
  return ThemeData(
    useMaterial3: true,
    colorScheme: scheme,
    scaffoldBackgroundColor: scheme.surface,
    visualDensity: VisualDensity.standard,
    textTheme: const TextTheme(
      headlineSmall: TextStyle(fontWeight: FontWeight.w600, height: 1.25),
      titleMedium: TextStyle(fontWeight: FontWeight.w600),
      bodyLarge: TextStyle(height: 1.45),
      bodyMedium: TextStyle(height: 1.4),
    ),
    appBarTheme: AppBarTheme(
      backgroundColor: scheme.surface,
      foregroundColor: scheme.onSurface,
      elevation: 0,
      centerTitle: false,
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        minimumSize: const Size(48, 48),
        textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(minimumSize: const Size(48, 48)),
    ),
    listTileTheme: const ListTileThemeData(minVerticalPadding: 12),
  );
}
