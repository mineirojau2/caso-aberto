"""Word error rate (WER) for the Phase 2 speech recognition test set.

Definitions (also in docs/metrics.md):

- Normalisation (version 2): Unicode NFC, lower case, numbers and times spelled out
  in pt-BR (``numbers_pt.py``), gender of 1 and 2 unified, every character that is
  not a letter or a digit becomes a space, runs of spaces collapse. Accents are
  kept, because a misspelt accent is a recognition error in Portuguese. Version 1
  did not spell numbers; it was replaced on the founder's decision of 2026-12-01.
- Edits: word-level Levenshtein distance (substitutions, deletions, insertions).
- Utterance WER: edits / reference words. Corpus WER: total edits / total reference
  words (it is not the mean of utterance WERs).
- Confidence intervals: percentile bootstrap over utterances, with a fixed seed.
"""

from __future__ import annotations

import random
import re
import unicodedata
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from caso_training.stt.numbers_pt import canonical_token, spell_numbers

BOOTSTRAP_SAMPLES = 1000
BOOTSTRAP_SEED = 20261201

_NON_WORD = re.compile(r"[^\w]+", re.UNICODE)


NORMALIZATION_VERSION = "2"


def normalize(text: str) -> list[str]:
    """Split text into normalised words, spelling numbers and keeping accents."""
    text = unicodedata.normalize("NFC", text).lower()
    text = spell_numbers(text)
    text = _NON_WORD.sub(" ", text).replace("_", " ")
    return [canonical_token(word) for word in text.split()]


def word_edits(reference: Sequence[str], hypothesis: Sequence[str]) -> int:
    """Levenshtein distance between two word sequences."""
    previous = list(range(len(hypothesis) + 1))
    for i, ref_word in enumerate(reference, start=1):
        current = [i]
        for j, hyp_word in enumerate(hypothesis, start=1):
            cost = 0 if ref_word == hyp_word else 1
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost))
        previous = current
    return previous[-1]


@dataclass(frozen=True)
class Pair:
    """One utterance: its reference and hypothesis texts."""

    reference: str
    hypothesis: str


@dataclass(frozen=True)
class Counts:
    """Edits and reference length for one utterance or a sum of utterances."""

    edits: int
    ref_words: int

    @property
    def wer(self) -> float:
        if self.ref_words == 0:
            raise ValueError("reference has no words")
        return self.edits / self.ref_words


def count(pair: Pair) -> Counts:
    reference = normalize(pair.reference)
    if not reference:
        raise ValueError("empty reference text")
    return Counts(word_edits(reference, normalize(pair.hypothesis)), len(reference))


def corpus_counts(pairs: Sequence[Pair]) -> Counts:
    total = Counts(0, 0)
    for pair in pairs:
        one = count(pair)
        total = Counts(total.edits + one.edits, total.ref_words + one.ref_words)
    return total


def corpus_wer(pairs: Sequence[Pair]) -> float:
    return corpus_counts(pairs).wer


def bootstrap_interval(
    values: Callable[[Sequence[int]], float],
    size: int,
    samples: int = BOOTSTRAP_SAMPLES,
    seed: int = BOOTSTRAP_SEED,
) -> tuple[float, float]:
    """95% percentile interval of ``values`` over resamples of indices 0..size-1."""
    if size == 0:
        raise ValueError("nothing to resample")
    rng = random.Random(seed)
    stats = sorted(values([rng.randrange(size) for _ in range(size)]) for _ in range(samples))
    low = stats[int(0.025 * (samples - 1))]
    high = stats[int(0.975 * (samples - 1))]
    return low, high


@dataclass(frozen=True)
class Interval:
    point: float
    low: float
    high: float


def wer_with_interval(pairs: Sequence[Pair]) -> Interval:
    per_utterance = [count(pair) for pair in pairs]

    def stat(indices: Sequence[int]) -> float:
        edits = sum(per_utterance[i].edits for i in indices)
        words = sum(per_utterance[i].ref_words for i in indices)
        return edits / words

    low, high = bootstrap_interval(stat, len(pairs))
    return Interval(corpus_wer(pairs), low, high)


def paired_difference(a: Sequence[Pair], b: Sequence[Pair]) -> Interval:
    """WER(a) minus WER(b) on the same utterances, with a paired bootstrap interval."""
    if len(a) != len(b):
        raise ValueError("paired comparison needs the same utterances in the same order")
    counts_a = [count(pair) for pair in a]
    counts_b = [count(pair) for pair in b]

    def stat(indices: Sequence[int]) -> float:
        ea = sum(counts_a[i].edits for i in indices)
        wa = sum(counts_a[i].ref_words for i in indices)
        eb = sum(counts_b[i].edits for i in indices)
        wb = sum(counts_b[i].ref_words for i in indices)
        return ea / wa - eb / wb

    low, high = bootstrap_interval(stat, len(a))
    return Interval(stat(range(len(a))), low, high)
