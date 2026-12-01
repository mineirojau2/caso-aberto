"""Belief tracker: estimates what the player knows and suspects.

The tracker sees only what a player sees: the answers given (act, emotion, intensity), whether
an answer contradicts a fact already learned, and the facts learned. It never reads the hidden
state of the simulation, so its errors are measurable against the simulated truth.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any

_DEFAULT_ACT_WEIGHTS: dict[str, float] = {
    "reveal": 0.0,
    "omit": 0.2,
    "deflect": 0.5,
    "deny": 0.3,
    "get_angry": 0.7,
    "concede": 0.6,
}
_DEFAULT_EMOTION_WEIGHTS: dict[str, float] = {"nervous": 0.3, "angry": 0.2, "calm": -0.1}


@dataclass(frozen=True)
class TrackerConfig:
    """Evidence weights, in logit units, for the suspicion update."""

    prior_logit: float = -2.0
    contradiction_weight: float = 1.5
    fact_mention_weight: float = 1.0
    act_weights: dict[str, float] = field(default_factory=lambda: dict(_DEFAULT_ACT_WEIGHTS))
    emotion_weights: dict[str, float] = field(
        default_factory=lambda: dict(_DEFAULT_EMOTION_WEIGHTS)
    )


@dataclass(frozen=True)
class Observation:
    """One thing the player perceived this turn."""

    target: str | None = None
    act: str | None = None
    emotion: str = "neutral"
    intensity: float = 0.0
    contradicted: bool = False
    new_facts: tuple[str, ...] = ()


def _mentions(char_id: str, statement: str) -> bool:
    """Whole-word match, so 'lia' does not match inside 'celia'."""
    return re.search(rf"(?<![\w]){re.escape(char_id)}(?![\w])", statement) is not None


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


class BeliefTracker:
    """Tracks known facts and a per-character suspicion in [0, 1]."""

    def __init__(
        self,
        case: dict[str, Any],
        characters: list[str],
        config: TrackerConfig | None = None,
    ) -> None:
        self._config = config or TrackerConfig()
        self._characters = list(characters)
        self._mentions: dict[str, tuple[str, ...]] = {
            fact["id"]: tuple(c for c in characters if _mentions(c, fact["statement"]))
            for fact in case["facts"]
        }
        self._logit: dict[str, float] = {c: self._config.prior_logit for c in characters}
        self.known_facts: list[str] = []

    def update(self, obs: Observation) -> None:
        """Fold one observation into the belief state."""
        cfg = self._config
        for fact_id in obs.new_facts:
            if fact_id in self.known_facts:
                continue
            self.known_facts.append(fact_id)
            for char_id in self._mentions.get(fact_id, ()):
                self._logit[char_id] += cfg.fact_mention_weight
        if obs.target is None or obs.act is None:
            return
        evidence = cfg.act_weights.get(obs.act, 0.0)
        evidence += cfg.emotion_weights.get(obs.emotion, 0.0) * obs.intensity
        if obs.contradicted:
            evidence += cfg.contradiction_weight
        self._logit[obs.target] += evidence

    def suspicion(self, char_id: str) -> float:
        return _sigmoid(self._logit[char_id])

    def top_suspect(self) -> str:
        """Most suspected character; ties go to the alphabetically first id."""
        return max(sorted(self._characters), key=lambda c: self._logit[c])

    def to_belief_state(self, current_line: str | None = None) -> dict[str, Any]:
        """Serialize as the `BeliefState` contract (schemas/remaining.schema.json)."""
        return {
            "schema_version": "0.1",
            "known_facts": list(self.known_facts),
            "suspicions": {c: round(self.suspicion(c), 6) for c in self._characters},
            "current_line": current_line,
        }
