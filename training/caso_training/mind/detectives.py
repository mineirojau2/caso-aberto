"""Simulated detectives of several styles, used for training and evaluation.

A detective never sees hidden state. It sees the tracker's suspicions, the clues it has not yet
examined, and how often it has already asked each character. Accusations are decided by the
game (when suspicion passes the style's threshold), so each style only chooses questions.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

TOPICS: tuple[str, ...] = ("crime", "other")


@dataclass(frozen=True)
class Action:
    kind: str  # "examine" or "ask"
    target: str
    topic: str = ""


@dataclass
class DetectiveView:
    """Everything a style may look at: observable state only."""

    characters: list[str]
    unexamined: list[str]
    suspicion: dict[str, float]
    crime_asks: dict[str, int]
    other_asks: dict[str, int]
    first_time: dict[str, str]
    motive_chars: set[str] = field(default_factory=set)


@dataclass(frozen=True)
class DetectiveStyle:
    name: str
    accuse_threshold: float


STYLES: dict[str, DetectiveStyle] = {
    "metodico": DetectiveStyle("metodico", accuse_threshold=0.85),
    "agressivo": DetectiveStyle("agressivo", accuse_threshold=0.6),
    "aleatorio": DetectiveStyle("aleatorio", accuse_threshold=0.75),
    "focado_horarios": DetectiveStyle("focado_horarios", accuse_threshold=0.7),
    "focado_motivos": DetectiveStyle("focado_motivos", accuse_threshold=0.7),
}


def choose_action(style: DetectiveStyle, view: DetectiveView, rng: np.random.Generator) -> Action:
    """Pick the next question or examination for a detective of this style."""
    chars = view.characters
    if style.name == "metodico":
        # Examine every clue first, then ask each character about the crime once, in order.
        if view.unexamined:
            return Action("examine", min(view.unexamined))
        least = min(chars, key=lambda c: view.crime_asks[c])
        return Action("ask", least, "crime")
    if style.name == "agressivo":
        # Keep pressing whoever is most suspected.
        top = max(chars, key=lambda c: view.suspicion[c])
        return Action("ask", top, "crime")
    if style.name == "aleatorio":
        options = [Action("examine", c) for c in sorted(view.unexamined)]
        options += [Action("ask", c, t) for c in chars for t in TOPICS]
        return options[int(rng.integers(len(options)))]
    if style.name == "focado_horarios":
        # Work through the characters in the order they appear in the timeline.
        in_time_order = sorted(chars, key=lambda c: (view.first_time.get(c, "99:99"), c))
        least = min(in_time_order, key=lambda c: view.crime_asks[c])
        return Action("ask", least, "crime")
    if style.name == "focado_motivos":
        # Start with characters who have a motive, then examine clues when they run out.
        ordered = sorted(chars, key=lambda c: (c not in view.motive_chars, view.other_asks[c]))
        first = ordered[0]
        if view.other_asks[first] == 0:
            return Action("ask", first, "other")
        if view.unexamined:
            return Action("examine", min(view.unexamined))
        return Action("ask", first, "crime")
    raise KeyError(f"unknown detective style: {style.name}")


MATCH_P = (
    0.9  # chance a detective of style S makes the action its rule picks (deterministic styles)
)


def action_likelihood(style_name: str, view: DetectiveView, action: Action) -> float:
    """How likely a detective of this style is to make `action` in `view`. Used by the estimator.

    Deterministic styles predict one action: a match is likely, a mismatch is not. The random
    style is uniform over its legal options, so every legal action has the same small chance.
    """
    if style_name == "aleatorio":
        options = [("examine", c) for c in view.unexamined]
        options += [("ask", c) for c in view.characters for _ in TOPICS]
        if (action.kind, action.target) in options:
            return 1.0 / len(options)
        return 1e-6
    predicted = choose_action(STYLES[style_name], view, np.random.default_rng(0))
    return MATCH_P if predicted == action else (1.0 - MATCH_P) / 4.0
