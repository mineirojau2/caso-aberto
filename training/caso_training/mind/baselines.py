"""Baseline responders: fixed and rule-based policies to compare against the learned one."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import numpy.typing as npt

from .game import ACTS, EMOTIONS, FEATURE_NAMES, Response

_IDX = {name: i for i, name in enumerate(FEATURE_NAMES)}
SUSPICION_LIMIT = 0.6


def fixed_omit(features: npt.NDArray[np.float64], head: int = 0) -> Response:
    """Always stays silent on the topic, with a calm face."""
    del features, head
    return Response("omit", "neutral", 0.2)


def rule_based(features: npt.NDArray[np.float64], head: int = 0) -> Response:
    """Hand-written rules: stay calm off-topic; deflect when pressed; otherwise omit."""
    del head
    if features[_IDX["topic_is_crime"]] < 0.5:
        return Response("omit", "calm", 0.2)
    if features[_IDX["culprit_suspicion"]] > SUSPICION_LIMIT:
        return Response("deflect", "nervous", 0.5)
    return Response("omit", "neutral", 0.3)


def uniform_random(rng: np.random.Generator) -> Callable[..., Response]:
    """Uniform over acts and emotions, uniform intensity. Returns a responder."""

    def respond(features: npt.NDArray[np.float64], head: int = 0) -> Response:
        del features, head
        act = ACTS[int(rng.integers(len(ACTS)))]
        emotion = EMOTIONS[int(rng.integers(len(EMOTIONS)))]
        return Response(act, emotion, float(rng.uniform()))

    return respond
