# Architecture

The engine has six modules, described in CLAUDE.md section 5: Ear (VAD and STT), World (case generation, verifier, truth table, fact checker), Mind (beliefs, policy, memory, learner), Mouth (dialogue generation), Voice (TTS and prosody), and an Orchestrator that connects them with streaming, early answers, barge-in and device profiling.

Data contracts are in `schemas/` (JSON Schema, the source of truth) and are validated in `training/caso_training/contracts.py`.

Diagram: see CLAUDE.md section 5.
