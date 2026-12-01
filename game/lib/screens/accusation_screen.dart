// TEMPORARY: silences deprecated_member_use for this file only. The analyzer suggests
// package:material_ui, whose license is not yet recorded (CLAUDE.md, rule 4). Remove this
// line and switch the import once the license is recorded in docs/third_party.md.
// ignore_for_file: deprecated_member_use

import 'package:flutter/material.dart';

import '../app/app_services.dart';
import '../engine/game_engine.dart';

import '../l10n/app_localizations.dart';

import '../widgets/states.dart';
import 'reveal_screen.dart';

/// Pick the culprit and the clues that prove it. A wrong accusation closes the case.
class AccusationScreen extends StatefulWidget {
  const AccusationScreen({super.key, required this.caseId});

  final String caseId;

  @override
  State<AccusationScreen> createState() => _AccusationScreenState();
}

class _AccusationScreenState extends State<AccusationScreen> {
  String? _suspectId;
  final _clueIds = <String>{};
  bool _submitting = false;

  Future<void> _submit() async {
    final l10n = AppLocalizations.of(context);
    final suspectId = _suspectId;
    if (suspectId == null) return;
    final engine = AppServices.of(context).engine;
    setState(() => _submitting = true);
    try {
      await engine.accuse(
        caseId: widget.caseId,
        suspectId: suspectId,
        clueIds: _clueIds.toList(),
      );
      if (!mounted) return;
      Navigator.of(context).pushReplacement(
        MaterialPageRoute<void>(
          builder: (_) => RevealScreen(caseId: widget.caseId),
        ),
      );
    } on GameEngineException {
      if (!mounted) return;
      setState(() => _submitting = false);
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(l10n.commonErrorBody)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final services = AppServices.of(context);
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(title: Text(l10n.accuseTitle)),
      body: SafeArea(
        child: AsyncView<CaseFile>(
          load: () => services.engine.loadCase(widget.caseId),
          builder: (context, file, _) {
            final clues = file.foundClues;
            return Column(
              children: [
                Expanded(
                  child: ListView(
                    padding: const EdgeInsets.all(16),
                    children: [
                      Semantics(
                        header: true,
                        child: Text(
                          l10n.accuseChooseSuspect,
                          style: theme.textTheme.titleMedium,
                        ),
                      ),
                      const SizedBox(height: 8),
                      for (final s in file.briefing.suspects)
                        Semantics(
                          button: true,
                          selected: _suspectId == s.id,
                          child: Card(
                            color: _suspectId == s.id
                                ? theme.colorScheme.primary.withValues(
                                    alpha: 0.18,
                                  )
                                : null,
                            child: ListTile(
                              title: Text(s.name),
                              subtitle: Text(s.role),
                              trailing: _suspectId == s.id
                                  ? const Icon(Icons.check)
                                  : null,
                              onTap: () => setState(() => _suspectId = s.id),
                            ),
                          ),
                        ),
                      const SizedBox(height: 16),
                      Semantics(
                        header: true,
                        child: Text(
                          l10n.accuseChooseClues,
                          style: theme.textTheme.titleMedium,
                        ),
                      ),
                      const SizedBox(height: 4),
                      if (clues.isEmpty)
                        Padding(
                          padding: const EdgeInsets.symmetric(vertical: 8),
                          child: Text(l10n.accuseNoClues),
                        )
                      else ...[
                        Text(l10n.accuseSelectedCount(_clueIds.length)),
                        for (final c in clues)
                          CheckboxListTile(
                            value: _clueIds.contains(c.id),
                            title: Text(c.title),
                            subtitle: Text(c.description),
                            onChanged: (v) => setState(() {
                              if (v == true) {
                                _clueIds.add(c.id);
                              } else {
                                _clueIds.remove(c.id);
                              }
                            }),
                          ),
                      ],
                      const SizedBox(height: 16),
                      Text(
                        l10n.accuseWarning,
                        style: theme.textTheme.bodySmall,
                      ),
                    ],
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                  child: SizedBox(
                    width: double.infinity,
                    child: FilledButton(
                      onPressed: (_suspectId == null || _submitting)
                          ? null
                          : _submit,
                      child: Text(l10n.accuseConfirm),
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
