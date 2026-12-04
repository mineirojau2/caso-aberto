"""Tests of the pt-BR number spelling used before WER (Phase 2)."""

from __future__ import annotations

import pytest

from caso_training.stt.numbers_pt import cardinal, spell_numbers
from caso_training.stt.wer import Pair, normalize, wer_with_interval


@pytest.mark.parametrize(
    ("number", "words"),
    [
        (0, "zero"),
        (1, "um"),
        (10, "dez"),
        (16, "dezesseis"),
        (21, "vinte e um"),
        (30, "trinta"),
        (100, "cem"),
        (101, "cento e um"),
        (110, "cento e dez"),
        (200, "duzentos"),
        (999, "novecentos e noventa e nove"),
        (1000, "mil"),
        (1500, "mil e quinhentos"),
        (1958, "mil novecentos e cinquenta e oito"),
        (2000, "dois mil"),
        (12345, "doze mil trezentos e quarenta e cinco"),
        (999999, "novecentos e noventa e nove mil novecentos e noventa e nove"),
    ],
)
def test_cardinals(number: int, words: str) -> None:
    assert cardinal(number) == words


def test_cardinal_out_of_range_is_an_error() -> None:
    with pytest.raises(ValueError):
        cardinal(1_000_000)


def test_times_are_read_as_hour_and_minutes() -> None:
    assert spell_numbers("às 21h10") == "às vinte e um e dez"
    assert spell_numbers("às 9:30") == "às nove e trinta"
    assert spell_numbers("às 21h") == "às vinte e um horas"
    assert spell_numbers("às 21:00") == "às vinte e um"


def test_invalid_time_is_left_alone() -> None:
    assert "vinte e cinco e setenta" not in spell_numbers("25h70")


def test_years_and_large_numbers() -> None:
    assert spell_numbers("em 1958") == "em mil novecentos e cinquenta e oito"
    assert spell_numbers("1234567") == "1234567"


def test_digits_and_words_normalise_to_the_same_tokens() -> None:
    assert normalize("21h10") == normalize("vinte e uma e dez")
    assert normalize("Quarto 3") == normalize("quarto três")


def test_gender_of_one_and_two_is_unified() -> None:
    assert normalize("uma chave") == normalize("um chave")
    assert normalize("duas pessoas") == normalize("dois pessoas")


def test_wer_counts_a_correct_transcript_with_digits_as_zero_errors() -> None:
    pairs = [Pair("onde você estava às vinte e uma e dez?", "onde você estava às 21h10")]
    assert wer_with_interval(pairs).point == 0.0


def test_a_wrong_number_still_counts_as_an_error() -> None:
    pairs = [Pair("onde você estava às vinte e uma e dez", "onde você estava às 21h20")]
    assert wer_with_interval(pairs).point > 0.0
