"""Generated cases for the automatic training screen: built by the Mundo from a seed, then verified.

The case is made by ``world.generator.generate`` and must pass ``world.verifier.verify`` before it
is used; a seed that fails is skipped and the next seed is tried, up to ``MAX_SEED_TRIES``. The
case document uses the same shape as ``export_case`` (schema 0.1), so ``load_case`` reads it back.
Its marker is SAMPLE, the same as the turns: the case is generated from a seed and is not a measurement (CLAUDE.md rule 1).
The fixed case in the engine assets is not changed by this module.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from caso_training.contracts import validate
from caso_training.dialogue.policy_rules import crime_minutes, suspect_questions
from caso_training.free_dialogue.session import CaseFile, SessionError
from caso_training.world.config import CRIME_ACTION_PREFIX
from caso_training.world.generator import generate
from caso_training.world.truth import format_time, parse_time
from caso_training.world.verifier import verify

GENERATED_MARKER = "SAMPLE"
DOCUMENT_SCHEMA_VERSION = "0.1"
MAX_SEED_TRIES = 50


@dataclass(frozen=True)
class GeneratedCase:
    """A verified case, ready for training. ``seed`` is the seed that produced it."""

    seed: int
    document: dict[str, Any]

    @property
    def case(self) -> CaseFile:
        document = self.document
        spec = document["spec"]
        return CaseFile(
            seed=int(spec["seed"]),
            marker=str(document["marker"]),
            spec=spec,
            questions=list(document["questions"]),
        )


def _name(who: str) -> str:
    return who.replace("_", " ").title()


def build_lore(spec: dict[str, Any]) -> dict[str, Any]:
    """Written lore for the case. It is text only: it reads the spec and never changes a fact.

    Every sentence is a reading of a spec field (place, era, rooms, roles, secrets, motives,
    timeline entries), so the lore cannot contradict the truth table. The lore does not define
    who was where; the timeline does.
    """
    place = str(spec["setting"]["place"])
    era = str(spec["setting"]["era"])
    rooms = ", ".join(str(r).replace("_", " ") for r in spec["setting"]["rooms"])
    history = [
        f"A {place} funciona desde {era}, com os cômodos: {rooms}.",
        "A pensão tem uma rotina de noite: chá, jornal e a última volta pela casa.",
    ]
    suspects: list[str] = []
    for character in spec["characters"]:
        who = str(character["id"])
        secret = character["secret"]
        line = f"{_name(who)}, {character['role']}: "
        line += f"guarda um segredo ({secret})." if secret else "não tem segredo declarado."
        if character["motive"]:
            line += f" Motivo declarado: {character['motive']}."
        suspects.append(line)
    timeline = sorted(spec["timeline"], key=lambda e: parse_time(str(e["t"])))
    night = []
    for event in timeline:
        action = str(event["action"])
        if action.startswith(CRIME_ACTION_PREFIX):
            action = action[len(CRIME_ACTION_PREFIX) :]
        room = str(event["where"]).replace("_", " ")
        night.append(f"{event['t']} · {_name(str(event['who']))} em {room}: {action}.")
    meetings: list[str] = []
    groups: dict[tuple[str, str], list[str]] = {}
    for event in spec["timeline"]:
        key = (str(event["t"]), str(event["where"]))
        groups.setdefault(key, []).append(_name(str(event["who"])))
    for (t, where), names in sorted(groups.items(), key=lambda item: parse_time(item[0][0])):
        if len(set(names)) > 1:
            meetings.append(
                f"A linha do tempo registra {' e '.join(sorted(set(names)))} em "
                f"{where.replace('_', ' ')} às {t}."
            )
    crime_event = next(e for e in timeline if str(e["action"]).startswith(CRIME_ACTION_PREFIX))
    crime = (
        f"O furto aparece na linha do tempo às {crime_event['t']}, no "
        f"{str(crime_event['where']).replace('_', ' ')}."
    )
    return {
        "history": history,
        "suspects": suspects,
        "night": night,
        "meetings": meetings,
        "crime": crime,
        "note": "Lore é texto de ficção. A verdade do caso é a tabela do spec.",
    }


def generate_case(seed: int) -> GeneratedCase:
    """The first verified case at or after ``seed``. Raises SessionError if none passes."""
    for candidate in range(seed, seed + MAX_SEED_TRIES):
        spec = generate(candidate)
        if not verify(spec).ok:
            continue
        errors = validate("CaseSpec", spec)
        if errors:
            raise SessionError(f"generated spec does not match CaseSpec: {errors[0]}")
        questions = [{"who": q.who, "minutes": q.minutes} for q in suspect_questions(spec)]
        document: dict[str, Any] = {
            "schema_version": DOCUMENT_SCHEMA_VERSION,
            "marker": GENERATED_MARKER,
            "spec": spec,
            "questions": questions,
            "lore": build_lore(spec),
        }
        return GeneratedCase(seed=candidate, document=document)
    raise SessionError(f"no verified case in seeds {seed}..{seed + MAX_SEED_TRIES - 1}")


def write_case(generated: GeneratedCase, out_dir: Path) -> Path:
    """Save the case document under ``out_dir`` and return its path."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"case_{GENERATED_MARKER}_seed{generated.seed:05d}.json"
    text = json.dumps(generated.document, ensure_ascii=False, indent=2) + "\n"
    path.write_text(text, encoding="utf-8")
    return path


def describe_case(spec: dict[str, Any], lore: dict[str, Any] | None = None) -> str:
    """The whole case in words: culprit, time and room of the crime, suspects, profiles, lies."""
    rooms = ", ".join(str(r).replace("_", " ") for r in spec["setting"]["rooms"])
    crime_event = next(
        e for e in spec["timeline"] if str(e["action"]).startswith(CRIME_ACTION_PREFIX)
    )
    lines = [
        f"Caso seed {int(spec['seed']):05d} ({GENERATED_MARKER}) · {spec['setting']['place']}, {spec['setting']['era']}",
        f"Culpado: {spec['culprit']}",
        f"Crime: {str(crime_event['action'])[len(CRIME_ACTION_PREFIX):]} · {format_time(crime_minutes(spec))} · "
        f"{str(crime_event['where']).replace('_', ' ')}",
        f"Cômodos: {rooms}",
        "",
        "Suspeitos:",
    ]
    lies = list(spec["planned_lies"])
    for character in spec["characters"]:
        who = str(character["id"])
        motive = character["motive"] or "nenhum motivo declarado"
        lines.append(
            f"- {who} ({character['role']}): segredo: {character['secret']}; motivo: {motive}"
        )
        for lie in (x for x in lies if x["by"] == who):
            lines.append(f"    mente sobre {lie['about']}: {lie['reason']}")
    lines.append("")
    lines.append(f"Mentiras planejadas no total: {len(lies)}")
    lines.append(
        "Horários do interrogatório: "
        + ", ".join(f"{q.who} {format_time(q.minutes)}" for q in suspect_questions(spec))
    )
    if lore is not None:
        lines.append("")
        lines.append("História:")
        lines.extend(f"  {x}" for x in lore["history"])
        lines.append("Suspeitos (lore):")
        lines.extend(f"  {x}" for x in lore["suspects"])
        lines.append("Noite (linha do tempo):")
        lines.extend(f"  {x}" for x in lore["night"])
        lines.append("Encontros registrados:")
        lines.extend(f"  {x}" for x in lore["meetings"] or ["  nenhum encontro registrado"])
        lines.append(str(lore["crime"]))
    return "\n".join(lines)
