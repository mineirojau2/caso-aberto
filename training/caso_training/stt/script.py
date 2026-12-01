"""Generate the pt-BR interrogation question script for the STT test set (Phase 2).

The script is deterministic: the same seed and templates always give the same
file. Names, places and rooms come from the Phase 3 generator (``world.config``),
written the way a speaker would say them. Times are spoken phrases, because the
recogniser must hear what a player would say, not digits.

Run from ``training/``::

    uv run python -m caso_training.stt.script --out ../tools/recorder/prompts/perguntas_pt_br_v1.json
"""

from __future__ import annotations

import argparse
import json
import random
import unicodedata
from pathlib import Path
from typing import Any

from caso_training.world.config import NAMES, PLACES, ROOMS

SCRIPT_VERSION = "1"
SCRIPT_SEED = 20261201
SCRIPT_SIZE = 300

# Spoken forms of the generator's character ids (ids are ASCII; speech needs accents).
NAME_DISPLAY: dict[str, str] = {
    "ary": "Ary",
    "celia": "Célia",
    "tito": "Tito",
    "rosa": "Rosa",
    "nilo": "Nilo",
    "ines": "Inês",
    "bento": "Bento",
    "lia": "Lia",
}

HOURS: tuple[str, ...] = (
    "às nove da noite",
    "às nove e meia da noite",
    "às dez da noite",
    "às dez e quinze da noite",
    "às dez e meia da noite",
    "às onze da noite",
    "às onze e dez da noite",
    "à meia-noite",
    "às sete e meia da noite",
    "às oito e quarenta da noite",
)

OBJECTS: tuple[str, ...] = (
    "o broche de esmeralda",
    "a chave do cofre",
    "o relógio de bolso",
    "a carta escondida",
    "a garrafa de vinho",
    "o dinheiro do cofre",
    "o colar de pérolas",
    "a agenda azul",
)

# Each template is pt-BR text with slots: {nome}, {outro}, {lugar}, {comodo}, {hora}, {objeto}.
TEMPLATES: tuple[str, ...] = (
    "Onde você estava {hora}?",
    "{nome}, o que você fez {hora}?",
    "Alguém pode confirmar onde você estava {hora}?",
    "Quem estava no {comodo} {hora}?",
    "Você ouviu algum barulho {hora}?",
    "Você discutiu com alguém {hora}?",
    "O que aconteceu exatamente {hora}?",
    "Você saiu do {comodo} antes {hora}?",
    "Você viu {objeto} pela última vez onde?",
    "Quando você viu {objeto} pela última vez?",
    "{objeto} estava no {comodo} quando você saiu?",
    "Você já tinha visto {objeto} antes?",
    "O que você sabe sobre {objeto}?",
    "Onde {objeto} foi encontrado, exatamente?",
    "Quem sabia que {objeto} estava guardado no {comodo}?",
    "Quanto valia {objeto}?",
    "{nome}, você conhecia a vítima?",
    "Há quanto tempo você trabalha na {lugar}?",
    "Por que você não estava na {lugar} naquela noite?",
    "Você tinha a chave do {comodo}?",
    "Quem mais tinha a chave do {comodo}?",
    "{nome} disse que você estava no jardim. Isso é verdade?",
    "{outro} afirma que viu você perto do {comodo}. Você confirma?",
    "Você esteve a sós com {outro} em algum momento da noite?",
    "Quantas pessoas estavam na {lugar} {hora}?",
    "Que horas você foi dormir?",
    "Onde você guardou suas coisas depois do jantar?",
    "Você pegou alguma coisa do {comodo} sem avisar ninguém?",
    "Com quem você discutiu naquela noite?",
    "Você tem alguém que comprove onde estava {hora}?",
    "Você sabe dizer se {outro} saiu da {lugar} naquela noite?",
    "Você deve dinheiro a alguém?",
    "Alguém te ofereceu dinheiro para ficar calado?",
    "Você sabe por que {objeto} sumiu?",
    "Por que você mentiu para o delegado?",
    "Você pode repetir o que disse sobre o {comodo}?",
    "Você já esteve no {comodo} sem permissão?",
    "Desde quando você conhece a família?",
    "Você percebeu algo estranho na {lugar} antes do jantar?",
    "Quem serviu o chá {hora}?",
    "Você foi ao {comodo} depois que as luzes se apagaram?",
    "Por que você voltou para a {lugar} tão tarde?",
    "Você trancou a porta do {comodo} ao sair?",
    "{nome}, você esteve com {outro} no jardim?",
    "Você sabe quem entrou pelo portão de trás?",
    "Você costuma andar pela casa de madrugada?",
    "Quanto tempo você ficou no {comodo}?",
    "Você acha que {outro} é capaz de mentir?",
    "Por que você está tão tenso agora?",
    "Você pode repetir isso mais devagar?",
    "Eu não entendi. Pode explicar de novo?",
    "Quero que você conte tudo desde o começo da noite.",
    "Não minta para mim. Onde você estava?",
    "Você tem alguma prova do que está dizendo?",
    "Mais alguém confirma o que você disse?",
    "Aonde você foi depois que saiu da {lugar}?",
    "Qual foi a última coisa que você viu no {comodo}?",
    "Você esteve com {objeto} nas mãos alguma vez?",
    "{nome} diz que você nunca entrou no {comodo}. Quem está falando a verdade?",
    "Por que você não contou isso antes?",
    "Você costuma falar com {outro} sobre dinheiro?",
    "Você foi visto perto da {lugar}. Por que estava lá?",
    "Você deixou a {lugar} com alguém?",
    "Você ainda tem a sua roupa daquela noite?",
)

SLOTS: tuple[str, ...] = ("{nome}", "{outro}", "{lugar}", "{comodo}", "{hora}", "{objeto}")


def room_display(room: str) -> str:
    """Spoken form of a room id, for example ``quarto_3`` becomes ``quarto 3``."""
    return room.replace("_", " ")


def _fill(template: str, rng: random.Random) -> tuple[str, dict[str, str]]:
    first, second = rng.sample(NAMES, 2)
    values = {
        "nome": NAME_DISPLAY[first],
        "outro": NAME_DISPLAY[second],
        "lugar": rng.choice(PLACES),
        "comodo": room_display(rng.choice(ROOMS)),
        "hora": rng.choice(HOURS),
        "objeto": rng.choice(OBJECTS),
    }
    text = template
    used: dict[str, str] = {}
    for slot in SLOTS:
        key = slot.strip("{}")
        if slot in text:
            used[key] = values[key]
            text = text.replace(slot, values[key])
    if text[:1].islower():
        text = text[:1].upper() + text[1:]
    return text, used


def build_script(seed: int = SCRIPT_SEED, size: int = SCRIPT_SIZE) -> list[dict[str, Any]]:
    """Return ``size`` distinct questions, ids ``Q001``..., in a fixed random order."""
    rng = random.Random(seed)
    seen: set[str] = set()
    items: list[dict[str, Any]] = []
    attempts = 0
    while len(items) < size:
        attempts += 1
        if attempts > size * 200:
            raise RuntimeError("could not build enough distinct questions from the templates")
        index = rng.randrange(len(TEMPLATES))
        text, slots = _fill(TEMPLATES[index], rng)
        if text in seen:
            continue
        seen.add(text)
        items.append(
            {
                "id": "",
                "text": text,
                "template": index,
                "slots": slots,
                "words": len(text.split()),
            }
        )
    for number, item in enumerate(items, start=1):
        item["id"] = f"Q{number:03d}"
    return items


def to_document(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Wrap the questions with the metadata the recorder and the WER tool need."""
    return {
        "script_version": SCRIPT_VERSION,
        "language": "pt-BR",
        "seed": SCRIPT_SEED,
        "count": len(items),
        "purpose": "STT test set (CLAUDE.md Phase 2): typical interrogation questions, read aloud",
        "normalization": "see caso_training/stt/wer.py",
        "items": items,
    }


def is_pt_br_text(text: str) -> bool:
    """True when every character is ASCII or a Latin letter used in Portuguese."""
    allowed = set("çãõáéíóúâêôàü")
    for char in text:
        if char.isascii():
            continue
        if char.lower() in allowed or unicodedata.category(char).startswith("P"):
            continue
        return False
    return True


def write_script(path: Path, document: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(document, ensure_ascii=False, indent=2) + "\n"
    path.write_text(text, encoding="utf-8")


def _main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    document = to_document(build_script())
    write_script(args.out, document)
    print(f"wrote {document['count']} questions to {args.out}")


if __name__ == "__main__":
    _main()
