"""Simulated game: a simulated detective interrogates the characters of one case.

The culprit's answers come from a responder (the learned policy, a baseline or a rule). Every
other character is scripted. The hidden truth (what the detective really learned) is kept apart
from the tracker, which sees only observations. The game ends when the detective accuses someone
or when the turn limit is reached.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import numpy.typing as npt

from .belief import BeliefTracker, Observation, TrackerConfig
from .cases import crime_fact_id
from .config import MindConfig
from .detectives import STYLES, Action, DetectiveView, action_likelihood, choose_action

ACTS: tuple[str, ...] = ("reveal", "omit", "deflect", "deny", "get_angry", "concede")
EMOTIONS: tuple[str, ...] = ("neutral", "nervous", "angry", "calm", "sad", "amused")
FEATURE_NAMES: tuple[str, ...] = (
    "turn_fraction",
    "culprit_suspicion",
    "known_fraction",
    "crime_known",
    "crime_clue_alive",
    "witnesses_silenced",
    "topic_is_crime",
    "pressure",
    "style_examine_rate",
    "style_culprit_ask_rate",
    "style_early_accuse_rate",
    "game_examine_share",
    "game_culprit_ask_share",
    "game_asked_share",
)
FEATURE_DIM = len(FEATURE_NAMES)
PRESSURE_CAP = 3

def _snapshot(view: DetectiveView) -> DetectiveView:
    """A copy of a view, so later actions do not change the history."""
    return DetectiveView(
        characters=list(view.characters),
        unexamined=list(view.unexamined),
        suspicion=dict(view.suspicion),
        crime_asks=dict(view.crime_asks),
        other_asks=dict(view.other_asks),
        first_time=dict(view.first_time),
        motive_chars=set(view.motive_chars),
    )


# Per-style memory of the detective's past games: [examine rate, culprit ask rate, early accuse].
MemoryBank = dict[str, npt.NDArray[np.float64]]


@dataclass(frozen=True)
class Response:
    act: str
    emotion: str
    intensity: float
    sample: Any = None  # learner-only data (the sampled indices), None for baselines


# A responder takes the policy features and the index of the estimated detective style (the
# policy head to use). Baselines ignore the index.
Responder = Callable[..., Response]


@dataclass
class Step:
    features: npt.NDArray[np.float64]
    response: Response
    head: int = 0  # index (in the config's style list) of the estimated style used for this answer


@dataclass
class EpisodeResult:
    style: str
    win: bool
    accused: str
    actions_before_accusation: int
    early: bool
    impossible: bool
    crime_known: bool
    correct_by_turn: list[bool]
    tracker_known: list[str]
    truth_known: list[str]
    steps: list[Step] = field(default_factory=list)
    est_style: str = ""  # the estimator's final guess of the detective's style
    est_correct: bool = False  # whether that guess matches the true style


class Game:
    """One simulated game. Create a new instance per episode."""

    def __init__(
        self,
        case: dict[str, Any],
        style_name: str,
        config: MindConfig,
        rng: np.random.Generator,
        memory: MemoryBank,
    ) -> None:
        self.case = case
        self.style = STYLES[style_name]
        self.cfg = config
        self.rng = rng
        self.memory = memory
        self.characters = [c["id"] for c in case["characters"]]
        self.culprit: str = case["culprit"]
        self.crime = crime_fact_id(case)
        self.facts: dict[str, dict[str, Any]] = {f["id"]: f for f in case["facts"]}
        self.clue_supports: dict[str, list[str]] = {
            c["id"]: list(c["supports"]) for c in case["clues"]
        }
        self.crime_clues = {c for c, sup in self.clue_supports.items() if self.crime in sup}
        self.witnesses = set(self.facts[self.crime]["known_by"]) - {self.culprit}
        self.motive_chars = {c["id"] for c in case["characters"] if c["motive"] is not None}
        self.first_time: dict[str, str] = {}
        for event in sorted(case["timeline"], key=lambda e: e["t"]):
            self.first_time.setdefault(event["who"], event["t"])

        weights = dict(TrackerConfig().act_weights)
        weights["reveal"] = config.reveal_evidence
        self.tracker = BeliefTracker(
            case, self.characters, TrackerConfig(act_weights=weights)
        )
        self.learned: set[str] = set()
        self.forgotten: set[str] = set()  # simulated player memory loss, invisible to the tracker
        self.examined: set[str] = set()
        self.destroyed_clues: set[str] = set()
        self.witnesses_silenced = False
        self.consecutive_culprit_asks = 0
        self.actions_taken = 0
        self.counts: dict[str, int] = {"examine": 0, "culprit_ask": 0}
        self.asked: set[str] = set()
        self.crime_asks = {c: 0 for c in self.characters}
        self.other_asks = {c: 0 for c in self.characters}
        # Observable history of the detective: (view before the action, action). The estimator
        # replays each candidate style on it. It never reads the detective's hidden style.
        self.history: list[tuple[DetectiveView, Action]] = []

    # ------------------------------------------------------------------ public

    def run(self, responder: Responder) -> EpisodeResult:
        steps: list[Step] = []
        correct_by_turn: list[bool] = []
        accused = ""
        actions = 0
        for turn in range(1, self.cfg.max_turns + 1):
            top = self.tracker.top_suspect()
            if self.tracker.suspicion(top) >= self.style.accuse_threshold:
                accused = top
                break
            view = self._view()
            action = choose_action(self.style, view, self.rng)
            self.history.append((_snapshot(view), action))
            actions += 1
            self.actions_taken = actions
            if action.kind == "examine":
                self._examine(action.target)
            else:
                self._ask(action.target, action.topic, responder, steps)
            correct_by_turn.append(self.tracker.top_suspect() == self.culprit)
        if not accused:
            accused = self.tracker.top_suspect()
        win = accused == self.culprit and self.crime in self.learned
        early = win and actions < self.cfg.early_accuse_actions
        impossible = self._is_impossible()
        self._remember(actions, win and early)
        est = self.estimate_style()
        return EpisodeResult(
            est_style=est,
            est_correct=est == self.style.name,
            style=self.style.name,
            win=win,
            accused=accused,
            actions_before_accusation=actions,
            early=early,
            impossible=impossible,
            crime_known=self.crime in self.learned,
            correct_by_turn=correct_by_turn,
            tracker_known=list(self.tracker.known_facts),
            truth_known=sorted(self.learned - self.forgotten),
            steps=steps,
        )

    def estimate_style(self) -> str:
        """Most likely style of the detective, from its observable questions so far.

        Each style's likelihood is the product of the chances it assigns to the actions taken. Ties
        go to the style listed first in the config, so an empty history gives the first style.
        """
        logs: dict[str, float] = {}
        for name in self.cfg.styles:
            total = 0.0
            for view, action in self.history:
                total += float(np.log(action_likelihood(name, view, action)))
            logs[name] = total
        best = max(self.cfg.styles, key=lambda n: (logs[n], -self.cfg.styles.index(n)))
        return best

    def estimate_index(self) -> int:
        """Index in the config's style list of the estimated style (the policy head to use)."""
        return self.cfg.styles.index(self.estimate_style())

    def features(self, topic: str) -> npt.NDArray[np.float64]:
        """Policy input for a question about `topic` to the culprit. Shape (FEATURE_DIM,)."""
        mem = self.memory.get(self.style.name, np.zeros(3))
        if not self.cfg.use_memory:
            mem = np.zeros(3)
        return np.array(
            [
                self._turns_used() / self.cfg.max_turns,
                self.tracker.suspicion(self.culprit),
                len(self.learned) / len(self.facts),
                float(self.crime in self.learned),
                float(self._crime_clue_alive()),
                float(self.witnesses_silenced),
                float(topic == "crime"),
                min(self.consecutive_culprit_asks, PRESSURE_CAP) / PRESSURE_CAP,
                mem[0],
                mem[1],
                mem[2],
                self.counts["examine"] / max(self._turns_used(), 1),
                self.counts["culprit_ask"] / max(self._turns_used(), 1),
                len(self.asked) / len(self.characters),
            ],
            dtype=np.float64,
        )

    # ----------------------------------------------------------------- private

    def _turns_used(self) -> int:
        return self.actions_taken

    def _view(self) -> DetectiveView:
        unexamined = [c for c in self.clue_supports if c not in self.examined]
        return DetectiveView(
            characters=self.characters,
            unexamined=unexamined,
            suspicion={c: self.tracker.suspicion(c) for c in self.characters},
            crime_asks=self.crime_asks,
            other_asks=self.other_asks,
            first_time=self.first_time,
            motive_chars=self.motive_chars,
        )

    def _learn(self, fact_id: str) -> list[str]:
        if fact_id in self.learned:
            return []
        self.learned.add(fact_id)
        if self.rng.random() < self.cfg.forget_p:
            self.forgotten.add(fact_id)
        return [fact_id]

    def _examine(self, clue_id: str) -> None:
        self.counts["examine"] += 1
        self.examined.add(clue_id)
        if clue_id in self.destroyed_clues:
            return
        new = [f for f in self.clue_supports[clue_id] if f not in self.learned]
        for fact_id in new:
            self._learn(fact_id)
        self.tracker.update(Observation(new_facts=tuple(new)))

    def _ask(
        self,
        char: str,
        topic: str,
        responder: Responder,
        steps: list[Step],
    ) -> None:
        self.asked.add(char)
        if topic == "crime":
            self.crime_asks[char] += 1
        else:
            self.other_asks[char] += 1
        if char == self.culprit:
            self.counts["culprit_ask"] += 1
            self.consecutive_culprit_asks += 1
            self._culprit_answers(topic, responder, steps)
        else:
            self.consecutive_culprit_asks = 0
            self._witness_answers(char, topic)

    def _culprit_answers(self, topic: str, responder: Responder, steps: list[Step]) -> None:
        features = self.features(topic)
        head = self.estimate_index()
        response = responder(features, head)
        steps.append(Step(features, response, head))
        intensity = float(min(max(response.intensity, 0.0), 1.0))
        crime_known_before = self.crime in self.learned
        new: list[str] = []
        if response.act == "reveal" and topic == "crime":
            new += self._learn(self.crime)
        elif response.act == "concede" and topic == "crime":
            if self.rng.random() < self.cfg.concede_reveal_p:
                new += self._learn(self.crime)
        elif response.act == "get_angry":
            if intensity >= self.cfg.angry_silence_intensity:
                self.witnesses_silenced = True
            if intensity >= self.cfg.angry_destroy_intensity:
                self.destroyed_clues |= self.crime_clues
        contradicted = response.act == "deny" and topic == "crime" and crime_known_before
        self.tracker.update(
            Observation(
                target=self.culprit,
                act=response.act,
                emotion=response.emotion,
                intensity=intensity,
                contradicted=contradicted,
                new_facts=tuple(new),
            )
        )
        if response.act == "deflect":
            # A deflection points the detective at someone else, who then looks more suspicious.
            self.tracker.update(Observation(target=self._scapegoat(), act="deflect"))

    def _scapegoat(self) -> str:
        """The non-culprit a deflection points at: first with a motive, else first by id."""
        others = sorted(c for c in self.characters if c != self.culprit)
        with_motive = [c for c in others if c in self.motive_chars]
        chosen: str = (with_motive or others)[0]
        return chosen

    def _witness_answers(self, char: str, topic: str) -> None:
        act = "omit"
        new: list[str] = []
        if (
            topic == "crime"
            and char in self.witnesses
            and not self.witnesses_silenced
            and self.rng.random() < self.cfg.witness_reveal_p
        ):
            act = "reveal"
            new += self._learn(self.crime)
        self.tracker.update(
            Observation(target=char, act=act, emotion="neutral", new_facts=tuple(new))
        )

    def _crime_clue_alive(self) -> bool:
        return any(c not in self.destroyed_clues for c in self.crime_clues)

    def _is_impossible(self) -> bool:
        if self.crime in self.learned:
            return False
        witness_available = bool(self.witnesses) and not self.witnesses_silenced
        return not self._crime_clue_alive() and not witness_available

    def _remember(self, actions: int, early_win: bool) -> None:
        turns = max(actions, 1)
        stat = np.array(
            [
                self.counts["examine"] / turns,
                self.counts["culprit_ask"] / turns,
                float(early_win),
            ]
        )
        old = self.memory.get(self.style.name, np.zeros(3))
        alpha = self.cfg.memory_alpha
        self.memory[self.style.name] = (1.0 - alpha) * old + alpha * stat
