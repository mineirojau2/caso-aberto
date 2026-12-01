"""Tests of the WER definitions in caso_training.stt.wer (Phase 2)."""

from __future__ import annotations

import pytest

from caso_training.stt.wer import (
    Pair,
    corpus_wer,
    count,
    normalize,
    paired_difference,
    word_edits,
    wer_with_interval,
)


def test_normalize_keeps_accents_and_drops_punctuation() -> None:
    assert normalize("Você, Célia? Às NOVE da noite!") == [
        "você",
        "célia",
        "às",
        "nove",
        "da",
        "noite",
    ]


def test_normalize_is_nfc() -> None:
    decomposed = "Inês".replace("ê", "ê")
    assert normalize(decomposed) == ["inês"]


def test_word_edits_basic_cases() -> None:
    assert word_edits(["a", "b", "c"], ["a", "b", "c"]) == 0
    assert word_edits(["a", "b", "c"], ["a", "x", "c"]) == 1
    assert word_edits(["a", "b", "c"], ["a", "c"]) == 1
    assert word_edits(["a", "b"], ["a", "b", "c", "d"]) == 2
    assert word_edits(["a", "b"], []) == 2


def test_utterance_wer_and_empty_hypothesis() -> None:
    assert count(Pair("onde você estava", "onde você estava")).wer == 0.0
    assert count(Pair("onde você estava", "")).wer == 1.0


def test_empty_reference_is_an_error() -> None:
    with pytest.raises(ValueError):
        count(Pair("  ...  ", "algo"))


def test_corpus_wer_is_not_the_mean_of_utterances() -> None:
    pairs = [Pair("um dois três quatro", "um dois três quatro"), Pair("cinco", "")]
    # 1 edit over 5 reference words; the mean of utterance WERs would be 0.5.
    assert corpus_wer(pairs) == pytest.approx(1 / 5)


def test_interval_is_deterministic_and_contains_point() -> None:
    pairs = [Pair("a b c", "a b c"), Pair("d e f", "d x f"), Pair("g h", "g")] * 5
    first = wer_with_interval(pairs)
    second = wer_with_interval(pairs)
    assert first == second
    assert first.low <= first.point <= first.high


def test_paired_difference_of_identical_models_is_zero() -> None:
    pairs = [Pair("a b c", "a b c"), Pair("d e", "d")]
    diff = paired_difference(pairs, pairs)
    assert diff.point == 0.0 and diff.low == 0.0 and diff.high == 0.0


def test_paired_difference_needs_same_utterances() -> None:
    with pytest.raises(ValueError):
        paired_difference([Pair("a", "a")], [Pair("a", "a"), Pair("b", "b")])
