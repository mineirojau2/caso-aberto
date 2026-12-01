"""Varied character sheets for generated pairs (seeded, reproducible).

The case generator has no personality or speech fields yet, so each character gets a
sheet drawn from fixed pools with a seeded RNG. The pools are placeholders for the
character-sheet work in Fase 7; they are not claims about any real speaker.
"""

from __future__ import annotations

import random
from typing import Any

PERSONALITY_POOL: tuple[str, ...] = (
    "reservado",
    "educado",
    "tagarela",
    "desconfiado",
    "orgulhoso",
    "tímido",
    "irônico",
    "prático",
)
SPEECH_POOL: tuple[str, ...] = (
    "frases curtas",
    "tom de conversa do dia a dia",
    "fala devagar e pensa antes",
    "usa expressões populares",
    "muda de assunto quando pressionado",
    "responde com outra pergunta",
)


def varied_sheet(character: dict[str, Any], rng: random.Random) -> dict[str, Any]:
    """A CharacterSheet (schema 0.1) for one character, drawn from the pools."""
    cid = str(character["id"])
    role = str(character["role"])
    traits = rng.sample(PERSONALITY_POOL, k=2)
    style = rng.sample(SPEECH_POOL, k=2)
    return {
        "schema_version": "0.1",
        "id": cid,
        "name": cid.replace("_", " ").title(),
        "personality": [f"{role} de uma casa de 1958", *traits],
        "speech_style": style,
        "voice": {"voice_id": f"placeholder_{cid}"},
        "secrets": [],
        "tells": [],
    }
