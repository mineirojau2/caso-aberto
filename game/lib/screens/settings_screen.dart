// TEMPORARY: silences deprecated_member_use for this file only. The analyzer suggests
// package:material_ui, whose license is not yet recorded (CLAUDE.md, rule 4). Remove this
// line and switch the import once the license is recorded in docs/third_party.md.
// ignore_for_file: deprecated_member_use

import 'package:flutter/material.dart';

import '../app/app_services.dart';
import '../app/app_settings.dart';
import '../engine_bridge.dart';
import '../engine/game_engine.dart';

import '../l10n/app_localizations.dart';

/// Play, language, device, privacy. Every change applies right away.
class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final services = AppServices.of(context);
    final settings = services.settings;
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(title: Text(l10n.settingsTitle)),
      body: SafeArea(
        child: ListenableBuilder(
          listenable: settings,
          builder: (context, _) {
            return ListView(
              padding: const EdgeInsets.all(16),
              children: [
                _SectionTitle(l10n.settingsSectionPlay),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text(l10n.settingsVoiceMode),
                  subtitle: Text(l10n.settingsVoiceModeBody),
                  value: settings.voiceMode,
                  onChanged: (v) =>
                      settings.changed(() => settings.voiceMode = v),
                ),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text(l10n.settingsCaptions),
                  value: settings.captionsAlwaysOn,
                  onChanged: (v) =>
                      settings.changed(() => settings.captionsAlwaysOn = v),
                ),
                const SizedBox(height: 8),
                Text(l10n.settingsFontSize),
                Slider(
                  value: settings.fontScale,
                  min: AppSettings.minFontScale,
                  max: AppSettings.maxFontScale,
                  divisions: 23,
                  label: '${(settings.fontScale * 100).round()}%',
                  onChanged: settings.setFontScale,
                ),
                Text(l10n.settingsFontSample, style: theme.textTheme.bodyLarge),
                const SizedBox(height: 16),
                Text(l10n.settingsDifficulty),
                const SizedBox(height: 8),
                SegmentedButton<CaseDifficulty>(
                  segments: [
                    ButtonSegment(
                      value: CaseDifficulty.easy,
                      label: Text(l10n.difficultyEasy),
                    ),
                    ButtonSegment(
                      value: CaseDifficulty.normal,
                      label: Text(l10n.difficultyNormal),
                    ),
                    ButtonSegment(
                      value: CaseDifficulty.hard,
                      label: Text(l10n.difficultyHard),
                    ),
                  ],
                  selected: {settings.difficulty},
                  onSelectionChanged: (s) =>
                      settings.changed(() => settings.difficulty = s.first),
                ),
                const SizedBox(height: 24),
                _SectionTitle(l10n.settingsSectionLanguage),
                SegmentedButton<Locale>(
                  segments: const [
                    ButtonSegment(
                      value: Locale('pt'),
                      label: Text('Português'),
                    ),
                    ButtonSegment(value: Locale('en'), label: Text('English')),
                    ButtonSegment(value: Locale('es'), label: Text('Español')),
                  ],
                  selected: {settings.locale},
                  onSelectionChanged: (s) => settings.setLocale(s.first),
                ),
                const SizedBox(height: 8),
                Text(
                  l10n.settingsLanguageNote,
                  style: theme.textTheme.bodySmall,
                ),
                const SizedBox(height: 24),
                _SectionTitle(l10n.settingsSectionDevice),
                FutureBuilder<String>(
                  future: EngineBridge().hello(),
                  builder: (context, snapshot) => ListTile(
                    contentPadding: EdgeInsets.zero,
                    title: Text(l10n.settingsEngine),
                    subtitle: Text(snapshot.data ?? '…'),
                  ),
                ),
                const SizedBox(height: 8),
                DropdownButtonFormField<PerformanceProfile>(
                  initialValue: settings.performanceProfile,
                  decoration: InputDecoration(
                    labelText: l10n.settingsPerformance,
                    border: const OutlineInputBorder(),
                  ),
                  items: [
                    DropdownMenuItem(
                      value: PerformanceProfile.automatic,
                      child: Text(l10n.profileAuto),
                    ),
                    DropdownMenuItem(
                      value: PerformanceProfile.economy,
                      child: Text(l10n.profileLow),
                    ),
                    DropdownMenuItem(
                      value: PerformanceProfile.balanced,
                      child: Text(l10n.profileBalanced),
                    ),
                    DropdownMenuItem(
                      value: PerformanceProfile.maximum,
                      child: Text(l10n.profileHigh),
                    ),
                  ],
                  onChanged: (v) {
                    if (v != null) {
                      settings.changed(() => settings.performanceProfile = v);
                    }
                  },
                ),
                const SizedBox(height: 24),
                _SectionTitle(l10n.settingsSectionPrivacy),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text(l10n.settingsTelemetry),
                  subtitle: Text(l10n.settingsTelemetryBody),
                  value: settings.telemetryOptIn,
                  onChanged: (v) =>
                      settings.changed(() => settings.telemetryOptIn = v),
                ),
                const SizedBox(height: 8),
                OutlinedButton(
                  onPressed: () => _confirmDelete(context),
                  child: Text(l10n.settingsDeleteLearning),
                ),
              ],
            );
          },
        ),
      ),
    );
  }

  Future<void> _confirmDelete(BuildContext context) async {
    final l10n = AppLocalizations.of(context);
    final engine = AppServices.of(context).engine;
    final messenger = ScaffoldMessenger.of(context);
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        content: Text(l10n.settingsDeleteConfirm),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: Text(l10n.commonCancel),
          ),
          FilledButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: Text(l10n.settingsDeleteLearning),
          ),
        ],
      ),
    );
    if (confirmed != true) return;
    try {
      await engine.deleteLearningData();
      messenger.showSnackBar(SnackBar(content: Text(l10n.settingsDeleted)));
    } on GameEngineException {
      messenger.showSnackBar(SnackBar(content: Text(l10n.commonErrorBody)));
    }
  }
}

class _SectionTitle extends StatelessWidget {
  const _SectionTitle(this.text);

  final String text;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Semantics(
        header: true,
        child: Text(text, style: Theme.of(context).textTheme.titleMedium),
      ),
    );
  }
}
