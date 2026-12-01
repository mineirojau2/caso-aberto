// TEMPORARY: silences deprecated_member_use for this file only. The analyzer suggests
// package:material_ui, whose license is not yet recorded (CLAUDE.md, rule 4). Remove this
// line and switch the import once the license is recorded in docs/third_party.md.
// ignore_for_file: deprecated_member_use

import 'package:flutter/material.dart';

import '../app/app_services.dart';
import '../engine/game_engine.dart';

import '../l10n/app_localizations.dart';

import '../widgets/states.dart';
import 'accusation_screen.dart';
import 'interrogation_screen.dart';
import 'reveal_screen.dart';

/// Investigation board: suspects, clues found, timeline and notes.
class BoardScreen extends StatefulWidget {
  const BoardScreen({super.key, required this.caseId});

  final String caseId;

  @override
  State<BoardScreen> createState() => _BoardScreenState();
}

class _BoardScreenState extends State<BoardScreen> {
  final _notes = TextEditingController();

  @override
  void dispose() {
    _notes.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final services = AppServices.of(context);

    return DefaultTabController(
      length: 4,
      child: Scaffold(
        appBar: AppBar(
          title: Text(l10n.boardTitle),
          bottom: TabBar(
            isScrollable: true,
            tabAlignment: TabAlignment.start,
            tabs: [
              Tab(text: l10n.boardTabSuspects),
              Tab(text: l10n.boardTabClues),
              Tab(text: l10n.boardTabTimeline),
              Tab(text: l10n.boardTabNotes),
            ],
          ),
        ),
        body: AsyncView<CaseFile>(
          load: () => services.engine.loadCase(widget.caseId),
          errorBody: l10n.boardErrorBody,
          builder: (context, file, reload) {
            final closed = file.status != CaseStatus.open;
            return Column(
              children: [
                if (closed)
                  MaterialBanner(
                    content: Text(
                      file.status == CaseStatus.solved
                          ? l10n.homeStatusSolved
                          : l10n.homeStatusWrong,
                    ),
                    actions: [
                      TextButton(
                        onPressed: () => Navigator.of(context).pushReplacement(
                          MaterialPageRoute<void>(
                            builder: (_) => RevealScreen(caseId: widget.caseId),
                          ),
                        ),
                        child: Text(l10n.revealTitle),
                      ),
                    ],
                  ),
                Expanded(
                  child: TabBarView(
                    children: [
                      _SuspectsTab(file: file, reload: reload),
                      _CluesTab(file: file),
                      _TimelineTab(file: file),
                      _NotesTab(controller: _notes),
                    ],
                  ),
                ),
                if (!closed)
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                    child: SizedBox(
                      width: double.infinity,
                      child: OutlinedButton(
                        onPressed: () => Navigator.of(context).pushReplacement(
                          MaterialPageRoute<void>(
                            builder: (_) =>
                                AccusationScreen(caseId: widget.caseId),
                          ),
                        ),
                        child: Text(l10n.boardAccuse),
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

class _SuspectsTab extends StatelessWidget {
  const _SuspectsTab({required this.file, required this.reload});

  final CaseFile file;
  final VoidCallback reload;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final theme = Theme.of(context);
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        for (final s in file.briefing.suspects)
          Card(
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(s.name, style: theme.textTheme.titleMedium),
                  Text(s.role),
                  const SizedBox(height: 6),
                  Text(s.description),
                  const SizedBox(height: 8),
                  OutlinedButton.icon(
                    onPressed: file.status != CaseStatus.open
                        ? null
                        : () async {
                            await Navigator.of(context).push(
                              MaterialPageRoute<void>(
                                builder: (_) => InterrogationScreen(
                                  caseId: file.id,
                                  suspect: s,
                                ),
                              ),
                            );
                            reload();
                          },
                    icon: const Icon(Icons.record_voice_over_outlined),
                    label: Text(l10n.boardInterrogate(s.name)),
                  ),
                ],
              ),
            ),
          ),
      ],
    );
  }
}

class _CluesTab extends StatelessWidget {
  const _CluesTab({required this.file});

  final CaseFile file;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final clues = file.foundClues;
    if (clues.isEmpty) {
      return EmptyState(
        icon: Icons.search,
        title: l10n.boardCluesCount(0),
        body: l10n.boardCluesEmpty,
      );
    }
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Text(l10n.boardCluesCount(clues.length)),
        const SizedBox(height: 8),
        for (final c in clues)
          Card(
            child: ListTile(
              title: Text(c.title),
              subtitle: Text(c.description),
              isThreeLine: true,
            ),
          ),
      ],
    );
  }
}

class _TimelineTab extends StatelessWidget {
  const _TimelineTab({required this.file});

  final CaseFile file;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    if (file.timeline.isEmpty) {
      return EmptyState(
        icon: Icons.timeline,
        title: l10n.boardTabTimeline,
        body: l10n.boardTimelineEmpty,
      );
    }
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        for (final entry in file.timeline)
          ListTile(
            leading: const Icon(Icons.circle, size: 10),
            title: Text(entry),
          ),
      ],
    );
  }
}

class _NotesTab extends StatelessWidget {
  const _NotesTab({required this.controller});

  final TextEditingController controller;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Padding(
      padding: const EdgeInsets.all(16),
      child: TextField(
        controller: controller,
        minLines: 8,
        maxLines: null,
        keyboardType: TextInputType.multiline,
        decoration: InputDecoration(
          labelText: l10n.boardNotesLabel,
          hintText: l10n.boardNotesHint,
          alignLabelWithHint: true,
          border: const OutlineInputBorder(),
        ),
      ),
    );
  }
}
