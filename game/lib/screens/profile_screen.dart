// TEMPORARY: silences deprecated_member_use for this file only. The analyzer suggests
// package:material_ui, whose license is not yet recorded (CLAUDE.md, rule 4). Remove this
// line and switch the import once the license is recorded in docs/third_party.md.
// ignore_for_file: deprecated_member_use

import 'package:flutter/material.dart';

import '../app/app_services.dart';
import '../engine/game_engine.dart';

import '../l10n/app_localizations.dart';

import '../widgets/states.dart';

/// Detective stats and how the suspects are adapting to the player.
class ProfileScreen extends StatelessWidget {
  const ProfileScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final services = AppServices.of(context);
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(title: Text(l10n.profileTitle)),
      body: SafeArea(
        child: AsyncView<DetectiveProfile>(
          load: services.engine.profile,
          errorBody: l10n.profileErrorBody,
          isEmpty: (p) => p.casesPlayed == 0,
          emptyBuilder: (context, _) => EmptyState(
            icon: Icons.person_outline,
            title: l10n.profileTitle,
            body: l10n.profileEmpty,
          ),
          builder: (context, p, _) {
            final accuracy = p.accusations == 0
                ? '—'
                : '${(p.correctAccusations * 100 / p.accusations).round()}%';
            return ListView(
              padding: const EdgeInsets.all(16),
              children: [
                Row(
                  children: [
                    Expanded(
                      child: _Stat(
                        label: l10n.profileCasesPlayed,
                        value: '${p.casesPlayed}',
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: _Stat(
                        label: l10n.profileSolved,
                        value: '${p.casesSolved}',
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: _Stat(
                        label: l10n.profileAccuracy,
                        value: accuracy,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 24),
                Semantics(
                  header: true,
                  child: Text(
                    l10n.profileAdaptationTitle,
                    style: theme.textTheme.titleMedium,
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  p.adaptationSummary == null
                      ? l10n.profileAdaptationEmpty
                      : l10n.profileAdaptationBody(p.adaptationSummary!),
                  style: theme.textTheme.bodyLarge,
                ),
              ],
            );
          },
        ),
      ),
    );
  }
}

class _Stat extends StatelessWidget {
  const _Stat({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Semantics(
      label: '$label: $value',
      child: ExcludeSemantics(
        child: Card(
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Column(
              children: [
                Text(value, style: theme.textTheme.headlineSmall),
                const SizedBox(height: 4),
                Text(
                  label,
                  textAlign: TextAlign.center,
                  style: theme.textTheme.bodySmall,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
