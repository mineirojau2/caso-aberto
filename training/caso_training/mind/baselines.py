"""Baseline responders: fixed and rule-based policies to compare against the learned one."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from .game import ACTS, EMOTIONS, FEATURE_NAMES, Response

_IDX = {name: i for i, name in enumerate(FEATURE_NAMES)}
SUSPICION_LIMIT = 0.6


def fixed_omit(features: np.ndarray) -> Response:
    """Always stays silent on the topic, with a calm face."""
    del features
    return Response("omit", "neutral", 0.2)


def rule_based(features: np.ndarray) -> Response:
    """Hand-written rules: stay calm off-topic; deflect when pressed; otherwise omit."""
    if features[_IDX["topic_is_crime"]] < 0.5:
        return Response("omit", "calm", 0.2)
    if features[_IDX["culprit_suspicion"]] > SUSPICION_LIMIT:
        return Response("deflect", "nervous", 0.5)
    return Response("omit", "neutral", 0.3)


def uniform_random(rng: np.random.Generator) -> Callable[[np.ndarray], Response]:
    """Uniform over acts and emotions, uniform intensity. Returns a responder."""

    def respond(features: np.ndarray) -> Response:
        del features
        act = ACTS[int(rng.integers(len(ACTS)))]
        emotion = EMOTIONS[int(rng.integers(len(EMOTIONS)))]
        return Response(act, emotion, float(rng.uniform()))

    return respond
