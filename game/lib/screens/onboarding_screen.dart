// TEMPORARY: silences deprecated_member_use for this file only. The analyzer suggests
// package:material_ui, whose license is not yet recorded (CLAUDE.md, rule 4). Remove this
// line and switch the import once the license is recorded in docs/third_party.md.
// ignore_for_file: deprecated_member_use

import 'dart:async';

import 'package:flutter/material.dart';

import '../app/app_services.dart';
import '../engine/game_engine.dart';

import '../l10n/app_localizations.dart';

import '../widgets/states.dart';
import 'home_screen.dart';

/// First run: explain the game, download models, test the microphone, pick a profile.
class OnboardingScreen extends StatefulWidget {
  const OnboardingScreen({super.key});

  @override
  State<OnboardingScreen> createState() => _OnboardingScreenState();
}

enum _Step { welcome, models, mic, profile }

class _OnboardingScreenState extends State<OnboardingScreen> {
  _Step _step = _Step.welcome;

  // Models step
  List<ModelInfo>? _models;
  bool _modelsLoadFailed = false;
  double? _progress;
  StreamSubscription<double>? _download;
  String? _downloadError;

  // Mic step
  bool? _micHeard;
  bool _micTesting = false;
  bool _micFailed = false;

  // Profile step: null until the player picks one, then the saved default applies.
  PerformanceProfile? _profileChoice;

  @override
  void dispose() {
    _download?.cancel();
    super.dispose();
  }

  Future<void> _loadModels() async {
    final engine = AppServices.of(context).engine;
    setState(() => _modelsLoadFailed = false);
    try {
      final models = await engine.modelStatus();
      if (!mounted) return;
      setState(() => _models = models);
    } on GameEngineException {
      if (!mounted) return;
      setState(() => _modelsLoadFailed = true);
    }
  }

  void _startDownload() {
    final engine = AppServices.of(context).engine;
    setState(() {
      _progress = 0;
      _downloadError = null;
    });
    _download = engine.downloadModels().listen(
      (value) {
        if (!mounted) return;
        setState(() => _progress = value);
      },
      onError: (Object _) {
        if (!mounted) return;
        setState(() {
          _progress = null;
          _downloadError = AppLocalizations.of(context).commonErrorBody;
        });
      },
      onDone: () {
        if (!mounted) return;
        setState(() => _progress = 1);
        _loadModels();
      },
    );
  }

  Future<void> _testMic() async {
    final engine = AppServices.of(context).engine;
    setState(() {
      _micTesting = true;
      _micFailed = false;
    });
    try {
      final heard = await engine.testMicrophone();
      if (!mounted) return;
      setState(() {
        _micHeard = heard;
        _micTesting = false;
      });
    } on GameEngineException {
      if (!mounted) return;
      setState(() {
        _micFailed = true;
        _micTesting = false;
      });
    }
  }

  void _next() {
    setState(() => _step = _Step.values[_step.index + 1]);
    if (_step == _Step.models && _models == null) {
      _loadModels();
    }
  }

  void _finish() {
    final services = AppServices.of(context);
    services.settings.changed(() {
      services.settings.performanceProfile =
          _profileChoice ?? services.settings.performanceProfile;
      services.settings.onboarded = true;
    });
    Navigator.of(context).pushReplacement(
      MaterialPageRoute<void>(builder: (_) => const HomeScreen()),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final content = switch (_step) {
      _Step.welcome => _welcome(l10n),
      _Step.models => _modelsStep(l10n),
      _Step.mic => _mic(l10n),
      _Step.profile => _profileStep(l10n),
    };
    final isLast = _step == _Step.profile;
    final canContinue = switch (_step) {
      _Step.welcome => true,
      _Step.models =>
        _progress == 1 || (_models?.every((m) => m.installed) ?? false),
      _Step.mic => true,
      _Step.profile => true,
    };

    return Scaffold(
      appBar: AppBar(
        leading: _step == _Step.welcome
            ? null
            : IconButton(
                tooltip: l10n.commonBack,
                icon: const Icon(Icons.arrow_back),
                onPressed: () =>
                    setState(() => _step = _Step.values[_step.index - 1]),
              ),
      ),
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16),
          child: Column(
            children: [
              Expanded(child: SingleChildScrollView(child: content)),
              const SizedBox(height: 12),
              SizedBox(
                width: double.infinity,
                child: FilledButton(
                  onPressed: !canContinue
                      ? null
                      : isLast
                      ? _finish
                      : _next,
                  child: Text(isLast ? l10n.onboardingStart : l10n.commonNext),
                ),
              ),
              const SizedBox(height: 16),
            ],
          ),
        ),
      ),
    );
  }

  static String _modelName(AppLocalizations l10n, String id) {
    return switch (id) {
      'ouvido' => l10n.modelEar,
      'mente' => l10n.modelMind,
      'boca' => l10n.modelMouth,
      _ => l10n.modelVoice,
    };
  }

  Widget _welcome(AppLocalizations l10n) {
    return _Section(
      title: l10n.onboardingWelcomeTitle,
      body: l10n.onboardingWelcomeBody,
      icon: Icons.search,
    );
  }

  Widget _modelsStep(AppLocalizations l10n) {
    if (_modelsLoadFailed) {
      return ErrorState(onRetry: _loadModels);
    }
    final models = _models;
    if (models == null) return const LoadingState();

    final totalMb = models.fold<int>(0, (sum, m) => sum + m.sizeMb);
    final downloading = _progress != null && _progress! < 1;
    final allReady = models.every((m) => m.installed) || _progress == 1;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _Section(
          title: l10n.onboardingModelsTitle,
          body: l10n.onboardingModelsBody('$totalMb'),
          icon: Icons.download_outlined,
        ),
        for (final m in models)
          ListTile(
            leading: Icon(
              m.installed ? Icons.check_circle : Icons.circle_outlined,
            ),
            title: Text(_modelName(l10n, m.id)),
            trailing: Text('${m.sizeMb} MB'),
          ),
        const SizedBox(height: 12),
        if (downloading)
          Semantics(
            liveRegion: true,
            child: Column(
              children: [
                LinearProgressIndicator(value: _progress),
                const SizedBox(height: 8),
                Text(
                  l10n.onboardingModelsProgress(
                    ((_progress ?? 0) * 100).round(),
                  ),
                ),
              ],
            ),
          )
        else if (allReady)
          Text(l10n.onboardingModelsDone)
        else
          OutlinedButton(
            onPressed: _startDownload,
            child: Text(l10n.onboardingModelsStart),
          ),
        if (_downloadError != null) ...[
          const SizedBox(height: 8),
          Text(
            _downloadError!,
            style: TextStyle(color: Theme.of(context).colorScheme.error),
          ),
        ],
      ],
    );
  }

  Widget _mic(AppLocalizations l10n) {
    final theme = Theme.of(context);
    final String? result;
    if (_micFailed) {
      result = l10n.commonErrorBody;
    } else if (_micHeard == true) {
      result = l10n.onboardingMicOk;
    } else if (_micHeard == false) {
      result = l10n.onboardingMicFail;
    } else {
      result = null;
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _Section(
          title: l10n.onboardingMicTitle,
          body: l10n.onboardingMicBody,
          icon: Icons.mic_none,
        ),
        const SizedBox(height: 8),
        FilledButton.tonal(
          onPressed: _micTesting ? null : _testMic,
          child: _micTesting
              ? const SizedBox(
                  height: 20,
                  width: 20,
                  child: CircularProgressIndicator(strokeWidth: 2),
                )
              : Text(l10n.onboardingMicTest),
        ),
        if (result != null) ...[
          const SizedBox(height: 12),
          Semantics(
            liveRegion: true,
            child: Text(
              result,
              style: TextStyle(
                color: _micHeard == true
                    ? theme.colorScheme.primary
                    : theme.colorScheme.error,
              ),
            ),
          ),
        ],
        const SizedBox(height: 8),
        TextButton(
          onPressed: () {
            final services = AppServices.of(context);
            services.settings.changed(
              () => services.settings.voiceMode = false,
            );
            _next();
          },
          child: Text(l10n.onboardingMicSkip),
        ),
      ],
    );
  }

  Widget _profileStep(AppLocalizations l10n) {
    final current =
        _profileChoice ?? AppServices.of(context).settings.performanceProfile;
    final options = [
      (PerformanceProfile.automatic, l10n.profileAuto, l10n.profileAutoDesc),
      (PerformanceProfile.economy, l10n.profileLow, l10n.profileLowDesc),
      (
        PerformanceProfile.balanced,
        l10n.profileBalanced,
        l10n.profileBalancedDesc,
      ),
      (PerformanceProfile.maximum, l10n.profileHigh, l10n.profileHighDesc),
    ];
    final theme = Theme.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _Section(
          title: l10n.onboardingProfileTitle,
          body: l10n.onboardingProfileBody,
          icon: Icons.tune,
        ),
        for (final (value, title, desc) in options)
          Semantics(
            button: true,
            selected: current == value,
            child: Card(
              color: current == value
                  ? theme.colorScheme.primary.withValues(alpha: 0.18)
                  : null,
              child: ListTile(
                title: Text(title),
                subtitle: Text(desc),
                trailing: current == value ? const Icon(Icons.check) : null,
                onTap: () => setState(() => _profileChoice = value),
              ),
            ),
          ),
      ],
    );
  }
}

class _Section extends StatelessWidget {
  const _Section({required this.title, required this.body, required this.icon});

  final String title;
  final String body;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.only(top: 16, bottom: 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          ExcludeSemantics(
            child: Icon(icon, size: 40, color: theme.colorScheme.primary),
          ),
          const SizedBox(height: 12),
          Semantics(
            header: true,
            child: Text(title, style: theme.textTheme.headlineSmall),
          ),
          const SizedBox(height: 8),
          Text(body, style: theme.textTheme.bodyLarge),
        ],
      ),
    );
  }
}
