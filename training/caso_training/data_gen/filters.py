"""Quality filters and automatic fact checks for generated lines (CLAUDE.md 5.2, 5.4).

A teacher line is accepted only if:
- the Mundo fiscal accepts the act and its claim (the act itself is legal);
- the Phase 4 checks pass: rooms and times match the claim, length is within max_words,
  no meta term (``check_reply`` in ``dialogue/loop.py``);
- it is not empty and has at least MIN_WORDS words;
- it does not repeat a planted secret of the speaker, when the case has one.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

from caso_training.dialogue.loop import _norm, check_reply
from caso_training.world.fiscal import ACCEPT, Claim, Fiscal

MIN_WORDS = 3
TOO_SHORT = "TOO_SHORT"
SECRET_LEAK = "SECRET_LEAK"
FISCAL_REJECT = "FISCAL_REJECT"
PT_ARTICLE = "PT_ARTICLE"
# "Ó" or "Ós" right before a time: the model wrote the Portuguese preposition "às" wrong.
_BAD_ARTICLE = re.compile(r"(?<![^\W\d_])Ós?\s*\d{1,2}\s*(?::|h)\s*\d{2}")


@dataclass(frozen=True)
class FilterResult:
    accepted: bool
    issues: tuple[str, ...] = field(default_factory=tuple)


def claim_from_dict(raw: dict[str, Any] | None) -> Claim | None:
    if raw is None:
        return None
    room = raw.get("room")
    t = raw.get("t")
    return Claim(
        kind=str(raw["kind"]),
        who=str(raw["who"]),
        room=None if room is None else str(room),
        t=None if t is None else str(t),
    )


def secret_of(spec: dict[str, Any], speaker: str) -> str | None:
    for character in spec["characters"]:
        if character["id"] == speaker:
            secret = character.get("secret")
            return None if not secret else str(secret)
    return None


def check_line(
    spec: dict[str, Any],
    fiscal: Fiscal,
    act: dict[str, Any],
    claim: Claim | None,
    line: str,
) -> FilterResult:
    """Run every filter on one candidate line. Empty issues means accepted."""
    issues: list[str] = []
    verdict = fiscal.check_act(act, claim)
    if verdict.decision != ACCEPT:
        issues.append(f"{FISCAL_REJECT}:{verdict.reason}")
    # NFC first: a letter written as O plus a combining accent must match the same rules.
    text = unicodedata.normalize("NFC", line.strip())
    if len(text.split()) < MIN_WORDS:
        issues.append(TOO_SHORT)
    secret = secret_of(spec, str(act["speaker"]))
    if secret is not None and _norm(secret) in _norm(text):
        issues.append(SECRET_LEAK)
    if _BAD_ARTICLE.search(text):
        issues.append(PT_ARTICLE)
    issues.extend(check_reply(spec, act, claim, text))
    return FilterResult(accepted=not issues, issues=tuple(issues))
