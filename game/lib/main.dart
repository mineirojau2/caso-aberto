// TEMPORARY: silences deprecated_member_use for this file only. The analyzer suggests
// package:material_ui, whose license is not yet confirmed (CLAUDE.md, rule 4). Remove this
// line and switch the import once the license is recorded in docs/third_party.md.
// ignore_for_file: deprecated_member_use

import 'package:flutter/material.dart';

import 'engine_bridge.dart';

void main() {
  runApp(const CasoAbertoApp());
}

class CasoAbertoApp extends StatelessWidget {
  const CasoAbertoApp({super.key, this.bridge});

  final EngineBridge? bridge;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Caso Aberto',
      theme: ThemeData(colorSchemeSeed: const Color(0xFF3B3B58), useMaterial3: true),
      home: HomeScreen(bridge: bridge ?? EngineBridge()),
    );
  }
}

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key, required this.bridge});

  final EngineBridge bridge;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Caso Aberto')),
      body: Center(
        child: FutureBuilder<String>(
          future: bridge.hello(),
          builder: (BuildContext context, AsyncSnapshot<String> snapshot) {
            if (snapshot.connectionState != ConnectionState.done) {
              return const CircularProgressIndicator();
            }
            return Padding(
              padding: const EdgeInsets.all(16),
              child: Text(
                snapshot.data ?? EngineBridge.fallbackMessage,
                key: const Key('engine-message'),
                style: Theme.of(context).textTheme.titleLarge,
                textAlign: TextAlign.center,
              ),
            );
          },
        ),
      ),
    );
  }
}
