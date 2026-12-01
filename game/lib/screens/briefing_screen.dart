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

/// What happened, where, and who the suspects are.
class BriefingScreen extends StatelessWidget {
  const BriefingScreen({super.key, required this.caseId});

  final String caseId;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final services = AppServices.of(context);
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(title: Text(l10n.briefingTitle)),
      body: SafeArea(
        child: AsyncView<CaseFile>(
          load: () => services.engine.loadCase(caseId),
          builder: (context, file, _) {
            final briefing = file.briefing;
            return Column(
              children: [
                Expanded(
                  child: ListView(
                    padding: const EdgeInsets.all(16),
                    children: [
                      Semantics(
                        header: true,
                        child: Text(
                          briefing.title,
                          style: theme.textTheme.headlineSmall,
                        ),
                      ),
                      const SizedBox(height: 16),
                      _Heading(l10n.briefingWhatTitle),
                      Text(briefing.what, style: theme.textTheme.bodyLarge),
                      const SizedBox(height: 16),
                      _Heading(l10n.briefingWhereTitle),
                      Text(briefing.where, style: theme.textTheme.bodyLarge),
                      const SizedBox(height: 16),
                      _Heading(l10n.briefingSuspectsTitle),
                      for (final s in briefing.suspects)
                        Card(
                          child: ListTile(
                            title: Text(s.name),
                            subtitle: Text('${s.role}. ${s.description}'),
                            isThreeLine: true,
                          ),
                        ),
                    ],
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                  child: SizedBox(
                    width: double.infinity,
                    child: FilledButton(
                      onPressed: () => Navigator.of(context).pushReplacement(
                        MaterialPageRoute<void>(
                          builder: (_) => BoardScreen(caseId: caseId),
                        ),
                      ),
                      child: Text(l10n.briefingOpenBoard),
                    ),
                  ),
                ),
              ],
            );
          },
        ),
      ),
    );
  }
}

class _Heading extends StatelessWidget {
  const _Heading(this.text);

  final String text;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 4),
      child: Semantics(
        header: true,
        child: Text(text, style: Theme.of(context).textTheme.titleMedium),
      ),
    );
  }
}
