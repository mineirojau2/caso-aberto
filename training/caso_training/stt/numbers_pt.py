"""Spell out numbers in Brazilian Portuguese before scoring WER (Phase 2).

Decision of the founder (2026-12-01): the reference and the hypothesis are both
converted to words, so "21h10" and "vinte e uma e dez" count as the same.

Scope, kept small on purpose:

- cardinals from 0 to 999 999, for example 1958 becomes "mil novecentos e cinquenta e oito";
- times "21h10", "21h" and "9:30", read as hour and minutes;
- gender of 1 and 2 is unified after spelling (um/uma, dois/duas), because the
  reference is read aloud and the engine chooses the form it likes. The same rule
  applies to both sides, so it does not hide errors that change the number.

Digits above 999 999 are left as they are and count as errors.
"""

from __future__ import annotations

import re

UNITS: tuple[str, ...] = (
    "zero",
    "um",
    "dois",
    "três",
    "quatro",
    "cinco",
    "seis",
    "sete",
    "oito",
    "nove",
)
TEENS: tuple[str, ...] = (
    "dez",
    "onze",
    "doze",
    "treze",
    "catorze",
    "quinze",
    "dezesseis",
    "dezessete",
    "dezoito",
    "dezenove",
)
TENS: tuple[str, ...] = (
    "",
    "",
    "vinte",
    "trinta",
    "quarenta",
    "cinquenta",
    "sessenta",
    "setenta",
    "oitenta",
    "noventa",
)
HUNDREDS: tuple[str, ...] = (
    "",
    "cento",
    "duzentos",
    "trezentos",
    "quatrocentos",
    "quinhentos",
    "seiscentos",
    "setecentos",
    "oitocentos",
    "novecentos",
)
MAX_SPELLED = 999_999

_TIME_HM = re.compile(r"(?<!\d)(\d{1,2})\s*[h:]\s*(\d{2})(?!\d)")
_HOUR = re.compile(r"(?<!\d)(\d{1,2})h(?![\w\d])")
_DIGITS = re.compile(r"(?<![\d,.])\d+(?![\d,.])")
_CANONICAL = {"uma": "um", "duas": "dois"}


def cardinal(number: int) -> str:
    """Spell a cardinal number from 0 to 999 999 in Brazilian Portuguese."""
    if not 0 <= number <= MAX_SPELLED:
        raise ValueError(f"cannot spell {number}")
    if number < 10:
        return UNITS[number]
    if number < 20:
        return TEENS[number - 10]
    if number < 100:
        tens, unit = divmod(number, 10)
        return TENS[tens] if unit == 0 else f"{TENS[tens]} e {UNITS[unit]}"
    if number < 1000:
        if number == 100:
            return "cem"
        hundreds, rest = divmod(number, 100)
        if rest == 0:
            return HUNDREDS[hundreds]
        return f"{HUNDREDS[hundreds]} e {cardinal(rest)}"
    thousands, rest = divmod(number, 1000)
    head = "mil" if thousands == 1 else f"{cardinal(thousands)} mil"
    if rest == 0:
        return head
    joiner = " e " if rest < 100 or rest % 100 == 0 else " "
    return f"{head}{joiner}{cardinal(rest)}"


def _spell_time(match: re.Match[str]) -> str:
    hour, minute = int(match.group(1)), int(match.group(2))
    if hour > 23 or minute > 59:
        return match.group(0)
    if minute == 0:
        return cardinal(hour)
    return f"{cardinal(hour)} e {cardinal(minute)}"


def _spell_digits(match: re.Match[str]) -> str:
    value = int(match.group(0))
    if value > MAX_SPELLED:
        return match.group(0)
    return cardinal(value)


def spell_numbers(text: str) -> str:
    """Replace times and numbers in ``text`` by words. Other text is untouched."""
    text = _TIME_HM.sub(_spell_time, text)
    text = _HOUR.sub(lambda m: f"{m.group(1)} horas", text)
    return _DIGITS.sub(_spell_digits, text)


def canonical_token(word: str) -> str:
    """Unify the gender of 1 and 2 (uma/um, duas/dois) on one token."""
    return _CANONICAL.get(word, word)
