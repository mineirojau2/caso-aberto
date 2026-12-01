// TEMPORARY: silences deprecated_member_use for this file only. The analyzer suggests
// package:material_ui, whose license is not yet recorded (CLAUDE.md, rule 4). Remove this
// line and switch the import once the license is recorded in docs/third_party.md.
// ignore_for_file: deprecated_member_use

import 'package:flutter/material.dart';

import '../app/app_services.dart';
import '../engine/game_engine.dart';

import '../l10n/app_localizations.dart';

import '../widgets/states.dart';

/// Questioning one suspect by voice or text, with captions and subtle tone.
class InterrogationScreen extends StatefulWidget {
  const InterrogationScreen({
    super.key,
    required this.caseId,
    required this.suspect,
  });

  final String caseId;
  final Suspect suspect;

  @override
  State<InterrogationScreen> createState() => _InterrogationScreenState();
}

enum _Activity { idle, recording, thinking }

class _InterrogationScreenState extends State<InterrogationScreen> {
  final _input = TextEditingController();
  final _scroll = ScrollController();
  final _revealedAudio = <int>{};

  CaseFile? _file;
  bool _loadFailed = false;
  _Activity _activity = _Activity.idle;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _load());
  }

  @override
  void dispose() {
    _input.dispose();
    _scroll.dispose();
    super.dispose();
  }

  GameEngine get _engine => AppServices.of(context).engine;

  Future<void> _load() async {
    setState(() => _loadFailed = false);
    try {
      final file = await _engine.loadCase(widget.caseId);
      if (!mounted) return;
      setState(() => _file = file);
    } on GameEngineException {
      if (!mounted) return;
      setState(() => _loadFailed = true);
    }
  }

  /// Reloads silently so the transcript updates without a spinner.
  Future<CaseFile?> _refresh() async {
    final file = await _engine.loadCase(widget.caseId);
    if (mounted) setState(() => _file = file);
    _scrollToEnd();
    return file;
  }

  void _scrollToEnd() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scroll.hasClients) {
        _scroll.animateTo(
          _scroll.position.maxScrollExtent,
          duration: const Duration(milliseconds: 200),
          curve: Curves.easeOut,
        );
      }
    });
  }

  void _showError(String message) {
    ScaffoldMessenger.of(context)
        .showSnackBar(SnackBar(content: Text(message)));
  }

  Future<void> _ask(String text) async {
    final trimmed = text.trim();
    if (trimmed.isEmpty || _activity != _Activity.idle) return;
    final l10n = AppLocalizations.of(context);
    setState(() => _activity = _Activity.thinking);
    try {
      final turn = await _engine.ask(
        caseId: widget.caseId,
        suspectId: widget.suspect.id,
        text: trimmed,
      );
      _input.clear();
      await _refresh();
      _announceClue(turn.newClue);
    } on GameEngineException {
      if (mounted) _showError(l10n.interrogateSendError);
    } finally {
      if (mounted) setState(() => _activity = _Activity.idle);
    }
  }

  Future<void> _toggleRecording() async {
    final l10n = AppLocalizations.of(context);
    if (_activity == _Activity.recording) {
      setState(() => _activity = _Activity.thinking);
      try {
        final heard = await _engine.transcribeRecording();
        if (!mounted) return;
        setState(() => _activity = _Activity.idle);
        await _ask(heard);
      } on GameEngineException {
        if (!mounted) return;
        setState(() => _activity = _Activity.idle);
        _showError(l10n.interrogateMicError);
      }
    } else if (_activity == _Activity.idle) {
      setState(() => _activity = _Activity.recording);
    }
  }

  Future<void> _showClue() async {
    final l10n = AppLocalizations.of(context);
    final file = _file;
    if (file == null || _activity != _Activity.idle) return;
    final clues = file.foundClues;
    if (clues.isEmpty) {
      _showError(l10n.interrogateNoCluesToShow);
      return;
    }
    final clueId = await showModalBottomSheet<String>(
      context: context,
      builder: (context) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Padding(
              padding: const EdgeInsets.all(16),
              child: Text(
                l10n.interrogateCluePickTitle,
                style: Theme.of(context).textTheme.titleMedium,
              ),
            ),
            for (final c in clues)
              ListTile(
                title: Text(c.title),
                subtitle: Text(c.description),
                onTap: () => Navigator.of(context).pop(c.id),
              ),
          ],
        ),
      ),
    );
    if (clueId == null || !mounted) return;
    setState(() => _activity = _Activity.thinking);
    try {
      final turn = await _engine.confront(
        caseId: widget.caseId,
        suspectId: widget.suspect.id,
        clueId: clueId,
      );
      await _refresh();
      _announceClue(turn.newClue);
    } on GameEngineException {
      if (mounted) _showError(l10n.interrogateSendError);
    } finally {
      if (mounted) setState(() => _activity = _Activity.idle);
    }
  }

  void _announceClue(Clue? clue) {
    if (clue == null || !mounted) return;
    _showError(AppLocalizations.of(context).interrogateNewClue(clue.title));
  }

  String _emotionLabel(AppLocalizations l10n, Emotion e) {
    return switch (e) {
      Emotion.neutral => l10n.emotionNeutral,
      Emotion.nervous => l10n.emotionNervous,
      Emotion.angry => l10n.emotionAngry,
      Emotion.calm => l10n.emotionCalm,
      Emotion.sad => l10n.emotionSad,
      Emotion.amused => l10n.emotionAmused,
    };
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final services = AppServices.of(context);
    final settings = services.settings;
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(title: Text(l10n.interrogateTitle(widget.suspect.name))),
      body: SafeArea(
        child: ListenableBuilder(
          listenable: settings,
          builder: (context, _) {
            if (_loadFailed) {
              return ErrorState(onRetry: _load);
            }
            final file = _file;
            if (file == null) return const LoadingState();

            final lines = file.transcripts[widget.suspect.id] ?? const [];
            final closed = file.status != CaseStatus.open;
            final textOnly = !settings.voiceMode;

            return Column(
              children: [
                _Header(
                  suspect: widget.suspect,
                  activity: _activity,
                  l10n: l10n,
                ),
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 12),
                  child: Wrap(
                    spacing: 8,
                    children: [
                      FilterChip(
                        label: Text(l10n.interrogateCaptions),
                        selected: settings.captionsAlwaysOn,
                        onSelected: (v) => settings.changed(
                          () => settings.captionsAlwaysOn = v,
                        ),
                      ),
                      FilterChip(
                        label: Text(l10n.interrogateTextMode),
                        selected: textOnly,
                        onSelected: (v) =>
                            settings.changed(() => settings.voiceMode = !v),
                      ),
                    ],
                  ),
                ),
                Expanded(
                  child: lines.isEmpty
                      ? Center(
                          child: Padding(
                            padding: const EdgeInsets.all(24),
                            child: Text(
                              l10n.interrogateTranscriptEmpty,
                              textAlign: TextAlign.center,
                            ),
                          ),
                        )
                      : ListView.builder(
                          controller: _scroll,
                          padding: const EdgeInsets.all(12),
                          itemCount: lines.length,
                          itemBuilder: (context, index) {
                            final line = lines[index];
                            final isLast = index == lines.length - 1;
                            return _Bubble(
                              line: line,
                              name: widget.suspect.name,
                              youLabel: l10n.interrogateYou,
                              showText:
                                  line.fromPlayer ||
                                  settings.captionsAlwaysOn ||
                                  !settings.voiceMode ||
                                  _revealedAudio.contains(index),
                              emotionText: line.emotion == null
                                  ? null
                                  : l10n.interrogateToneLabel(
                                      _emotionLabel(l10n, line.emotion!),
                                    ),
                              onRevealAudio: () =>
                                  setState(() => _revealedAudio.add(index)),
                              liveRegion: isLast && !line.fromPlayer,
                            );
                          },
                        ),
                ),
                if (_activity == _Activity.thinking)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 4),
                    child: Text(
                      l10n.interrogateThinking,
                      style: theme.textTheme.bodySmall,
                    ),
                  ),
                if (_activity == _Activity.recording)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 4),
                    child: Text(
                      l10n.interrogateMicHint,
                      style: theme.textTheme.bodySmall,
                    ),
                  ),
                _InputBar(
                  controller: _input,
                  enabled: !closed && _activity == _Activity.idle,
                  recording: _activity == _Activity.recording,
                  showMic: !textOnly,
                  onSend: () => _ask(_input.text),
                  onMic: _toggleRecording,
                  onShowClue: closed ? null : _showClue,
                  l10n: l10n,
                ),
              ],
            );
          },
        ),
      ),
    );
  }
}

class _Header extends StatelessWidget {
  const _Header({
    required this.suspect,
    required this.activity,
    required this.l10n,
  });

  final Suspect suspect;
  final _Activity activity;
  final AppLocalizations l10n;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final (icon, label) = switch (activity) {
      _Activity.recording => (Icons.mic, l10n.interrogateListening),
      _Activity.thinking => (Icons.more_horiz, l10n.interrogateSpeaking),
      _Activity.idle => (Icons.hearing, l10n.interrogateIdle),
    };
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      color: theme.colorScheme.primary.withValues(alpha: 0.08),
      child: Row(
        children: [
          CircleAvatar(
            radius: 24,
            child: ExcludeSemantics(child: Text(suspect.name.substring(0, 1))),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(suspect.name, style: theme.textTheme.titleMedium),
                Text(suspect.role),
              ],
            ),
          ),
          Semantics(
            liveRegion: true,
            label: label,
            child: Row(
              children: [
                ExcludeSemantics(child: Icon(icon, size: 18)),
                const SizedBox(width: 4),
                Text(label, style: theme.textTheme.bodySmall),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _Bubble extends StatelessWidget {
  const _Bubble({
    required this.line,
    required this.name,
    required this.youLabel,
    required this.showText,
    required this.emotionText,
    required this.onRevealAudio,
    required this.liveRegion,
  });

  final TranscriptLine line;
  final String name;
  final String youLabel;
  final bool showText;
  final String? emotionText;
  final VoidCallback onRevealAudio;
  final bool liveRegion;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final fromPlayer = line.fromPlayer;
    final body = showText
        ? Text(line.text)
        : InkWell(
            onTap: onRevealAudio,
            child: Padding(
              padding: const EdgeInsets.symmetric(vertical: 4),
              child: Text(
                '🔈 ${AppLocalizations.of(context).interrogateAudioReply}',
                style: theme.textTheme.bodyMedium,
              ),
            ),
          );

    return Align(
      alignment: fromPlayer ? Alignment.centerRight : Alignment.centerLeft,
      child: ConstrainedBox(
        constraints: BoxConstraints(
          maxWidth: MediaQuery.sizeOf(context).width * 0.8,
        ),
        child: Container(
          margin: const EdgeInsets.symmetric(vertical: 4),
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: fromPlayer
                ? theme.colorScheme.primary.withValues(alpha: 0.16)
                : theme.colorScheme.surfaceContainerHighest,
            borderRadius: BorderRadius.circular(12),
          ),
          child: Semantics(
            liveRegion: liveRegion,
            label: fromPlayer
                ? '$youLabel: ${line.text}'
                : '$name: ${line.text}',
            child: ExcludeSemantics(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  body,
                  if (!fromPlayer && emotionText != null) ...[
                    const SizedBox(height: 6),
                    Text(
                      emotionText!,
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: theme.colorScheme.onSurface.withValues(
                          alpha: 0.75,
                        ),
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _InputBar extends StatelessWidget {
  const _InputBar({
    required this.controller,
    required this.enabled,
    required this.recording,
    required this.showMic,
    required this.onSend,
    required this.onMic,
    required this.onShowClue,
    required this.l10n,
  });

  final TextEditingController controller;
  final bool enabled;
  final bool recording;
  final bool showMic;
  final VoidCallback onSend;
  final VoidCallback onMic;
  final VoidCallback? onShowClue;
  final AppLocalizations l10n;

  @override
  Widget build(BuildContext context) {
    return Material(
      elevation: 4,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(12, 8, 12, 12),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: controller,
                    enabled: enabled,
                    minLines: 1,
                    maxLines: 3,
                    textInputAction: TextInputAction.send,
                    onSubmitted: (_) => onSend(),
                    decoration: InputDecoration(
                      hintText: l10n.interrogateTextHint,
                      border: const OutlineInputBorder(),
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                IconButton.filled(
                  tooltip: l10n.interrogateSend,
                  onPressed: enabled ? onSend : null,
                  icon: const Icon(Icons.send),
                  constraints: const BoxConstraints(
                    minWidth: 48,
                    minHeight: 48,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Row(
              children: [
                if (showMic)
                  Expanded(
                    child: FilledButton.tonalIcon(
                      onPressed: (enabled || recording) ? onMic : null,
                      icon: Icon(recording ? Icons.stop : Icons.mic),
                      label: Text(
                        recording
                            ? l10n.interrogateMicStop
                            : l10n.interrogateMicStart,
                      ),
                    ),
                  ),
                if (showMic) const SizedBox(width: 8),
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: onShowClue,
                    icon: const Icon(Icons.find_in_page_outlined),
                    label: Text(l10n.interrogateShowClue),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
