// TEMPORARY: silences deprecated_member_use for this file only. The analyzer suggests
// package:material_ui, whose license is not yet recorded (CLAUDE.md, rule 4). Remove this
// line and switch the import once the license is recorded in docs/third_party.md.
// ignore_for_file: deprecated_member_use

import 'package:flutter/material.dart';

import '../app/app_services.dart';
import '../engine/game_engine.dart';

import '../l10n/app_localizations.dart';

import '../widgets/states.dart';
import 'board_screen.dart';
import 'briefing_screen.dart';
import 'profile_screen.dart';
import 'reveal_screen.dart';
import 'settings_screen.dart';

/// Start screen: new case, continue, history, profile and settings.
class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  bool _starting = false;

  /// Bumped after returning from a case so the lists load again.
  int _version = 0;

  Future<void> _newCase() async {
    final services = AppServices.of(context);
    final l10n = AppLocalizations.of(context);
    setState(() => _starting = true);
    try {
      final file = await services.engine.startCase(
        services.settings.difficulty,
      );
      if (!mounted) return;
      await _open(BriefingScreen(caseId: file.id));
    } on GameEngineException {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(l10n.commonErrorBody)));
    } finally {
      if (mounted) setState(() => _starting = false);
    }
  }

  Future<void> _open(Widget screen) async {
    await Navigator.of(context)
        .push(MaterialPageRoute<void>(builder: (_) => screen));
    if (mounted) setState(() => _version++);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final services = AppServices.of(context);
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.homeTitle),
        actions: [
          IconButton(
            tooltip: l10n.homeProfile,
            icon: const Icon(Icons.person_outline),
            onPressed: () => _open(const ProfileScreen()),
          ),
          IconButton(
            tooltip: l10n.homeSettings,
            icon: const Icon(Icons.settings_outlined),
            onPressed: () => _open(const SettingsScreen()),
          ),
        ],
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            SizedBox(
              width: double.infinity,
              child: FilledButton.icon(
                onPressed: _starting ? null : _newCase,
                icon: _starting
                    ? const SizedBox(
                        height: 18,
                        width: 18,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.add),
                label: Text(l10n.homeNewCase),
              ),
            ),
            const SizedBox(height: 8),
            _EngineStatusLine(engine: services.engine),
            const SizedBox(height: 16),
            KeyedSubtree(
              key: ValueKey('current-$_version'),
              child: AsyncView<CaseSummary?>(
                load: services.engine.currentCase,
                isEmpty: (c) => c == null,
                emptyBuilder: (context, _) => Padding(
                  padding: const EdgeInsets.symmetric(vertical: 8),
                  child: Text(l10n.homeNoCurrent),
                ),
                builder: (context, current, _) => current == null
                    ? const SizedBox.shrink()
                    : OutlinedButton.icon(
                        onPressed: () => _open(BoardScreen(caseId: current.id)),
                        icon: const Icon(Icons.play_arrow),
                        label: Text(l10n.homeContinue),
                      ),
              ),
            ),
            const SizedBox(height: 24),
            Semantics(
              header: true,
              child: Text(l10n.homeHistory, style: theme.textTheme.titleMedium),
            ),
            const SizedBox(height: 8),
            KeyedSubtree(
              key: ValueKey('history-$_version'),
              child: AsyncView<List<CaseSummary>>(
                load: services.engine.listCases,
                isEmpty: (list) => list.isEmpty,
                emptyBuilder: (context, _) => EmptyState(
                  icon: Icons.folder_open,
                  title: l10n.homeHistoryEmpty,
                  body: l10n.homeHistoryEmptyBody,
                ),
                builder: (context, cases, _) => Column(
                  children: [
                    for (final c in cases)
                      Card(
                        child: ListTile(
                          title: Text(c.title),
                          subtitle: Text(_statusLabel(l10n, c.status)),
                          trailing: const Icon(Icons.chevron_right),
                          onTap: () => _open(
                            c.status == CaseStatus.open
                                ? BoardScreen(caseId: c.id)
                                : RevealScreen(caseId: c.id),
                          ),
                        ),
                      ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  static String _statusLabel(AppLocalizations l10n, CaseStatus status) {
    return switch (status) {
      CaseStatus.open => l10n.homeStatusOpen,
      CaseStatus.solved => l10n.homeStatusSolved,
      CaseStatus.wrongAccusation => l10n.homeStatusWrong,
    };
  }
}

/// Says which engine runs this game and which Boca answers, so no one mistakes the
/// scripted demo or the control replies for the language model (CLAUDE.md, rule 1).
class _EngineStatusLine extends StatelessWidget {
  const _EngineStatusLine({required this.engine});

  final GameEngine engine;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return FutureBuilder<EngineInfo>(
      future: engine.info(),
      builder: (context, snapshot) {
        final info = snapshot.data;
        if (info == null) return const SizedBox.shrink();
        final text = !info.native
            ? l10n.homeEngineScripted
            : info.bocaOnDevice
                ? l10n.homeEngineModel(info.bocaName)
                : l10n.homeEngineControl;
        return Text(text, style: Theme.of(context).textTheme.bodySmall);
      },
    );
  }
}
