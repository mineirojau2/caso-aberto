// TEMPORARY: silences deprecated_member_use for this file only. The analyzer suggests
// package:material_ui, whose license is not yet recorded (CLAUDE.md, rule 4). Remove this
// line and switch the import once the license is recorded in docs/third_party.md.
// ignore_for_file: deprecated_member_use

import 'package:flutter/material.dart';

import '../app/app_services.dart';
import '../engine/game_engine.dart';

import '../l10n/app_localizations.dart';

import '../widgets/states.dart';
import 'briefing_screen.dart';

/// Full solution, every lie told, the chain of deduction and the missed clues.
class RevealScreen extends StatelessWidget {
  const RevealScreen({super.key, required this.caseId});

  final String caseId;

  Future<(CaseFile, CaseReveal)> _load(GameEngine engine) async {
    final file = await engine.loadCase(caseId);
    final reveal = await engine.reveal(caseId);
    return (file, reveal);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final services = AppServices.of(context);
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(title: Text(l10n.revealTitle)),
      body: SafeArea(
        child: AsyncView<(CaseFile, CaseReveal)>(
          load: () => _load(services.engine),
          builder: (context, data, _) {
            final (file, reveal) = data;
            final solved = file.status == CaseStatus.solved;
            final names = {
              for (final s in file.briefing.suspects) s.id: s.name,
            };
            final cluesById = {for (final c in file.clues) c.id: c.title};

            return Column(
              children: [
                Expanded(
                  child: ListView(
                    padding: const EdgeInsets.all(16),
                    children: [
                      Semantics(
                        header: true,
                        child: Text(
                          solved ? l10n.revealCorrect : l10n.revealWrong,
                          style: theme.textTheme.headlineSmall,
                        ),
                      ),
                      const SizedBox(height: 16),
                      _Heading(l10n.revealSolution),
                      Text(reveal.solution),
                      const SizedBox(height: 16),
                      _Heading(l10n.revealChain),
                      for (var i = 0; i < reveal.deductionChain.length; i++)
                        ListTile(
                          leading: CircleAvatar(
                            radius: 14,
                            child: Text('${i + 1}'),
                          ),
                          title: Text(reveal.deductionChain[i]),
                        ),
                      const SizedBox(height: 16),
                      _Heading(l10n.revealLies),
                      if (reveal.lies.isEmpty)
                        Text(l10n.revealNoLies)
                      else
                        for (final lie in reveal.lies)
                          Card(
                            child: Padding(
                              padding: const EdgeInsets.all(12),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    l10n.revealLiesFor(
                                      names[lie.suspectId] ?? '',
                                    ),
                                  ),
                                  const SizedBox(height: 4),
                                  Text(
                                    '"${lie.said}"',
                                    style: const TextStyle(
                                      fontStyle: FontStyle.italic,
                                    ),
                                  ),
                                  const SizedBox(height: 6),
                                  Text(l10n.revealTruth(lie.truth)),
                                ],
                              ),
                            ),
                          ),
                      const SizedBox(height: 16),
                      _Heading(l10n.revealMissed),
                      if (reveal.missedClueIds.isEmpty)
                        Text(l10n.revealNoneMissed)
                      else
                        for (final id in reveal.missedClueIds)
                          ListTile(
                            leading: const Icon(Icons.search_off),
                            title: Text(cluesById[id] ?? id),
                          ),
                    ],
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      SizedBox(
                        width: double.infinity,
                        child: FilledButton(
                          onPressed: () async {
                            final file = await services.engine.startCase(
                              services.settings.difficulty,
                            );
                            if (!context.mounted) return;
                            Navigator.of(context).pushAndRemoveUntil(
                              MaterialPageRoute<void>(
                                builder: (_) => BriefingScreen(caseId: file.id),
                              ),
                              (route) => route.isFirst,
                            );
                          },
                          child: Text(l10n.revealPlayAgain),
                        ),
                      ),
                      const SizedBox(height: 8),
                      SizedBox(
                        width: double.infinity,
                        child: OutlinedButton(
                          onPressed: () =>
                              Navigator.of(context).popUntil((r) => r.isFirst),
                          child: Text(l10n.revealBackHome),
                        ),
                      ),
                    ],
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
      padding: const EdgeInsets.only(bottom: 6),
      child: Semantics(
        header: true,
        child: Text(text, style: Theme.of(context).textTheme.titleMedium),
      ),
    );
  }
}
