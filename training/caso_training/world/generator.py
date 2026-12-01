"""Symbolic CaseSpec generator. Same seed, same case (CLAUDE.md rule 8).

The generator builds a case that is solvable by construction. It does not
trust itself: ``verifier.verify`` checks every output independently.
"""

from __future__ import annotations

import random
from typing import Any

from caso_training.world.config import (
    ALIBI_ACTION,
    CRIME_ACTION_PREFIX,
    CRIME_WINDOW_MINUTES,
    DAY_START_MINUTES,
    ERAS,
    EXTRA_LIES_RANGE,
    FALSE_CLUES_RANGE,
    MOTIVES,
    NAMES,
    NOISE_ACTIONS,
    PLACES,
    ROOMS,
    ROOMS_RANGE,
    SCHEMA_VERSION,
    SECRETS,
    SUSPECTS_RANGE,
    TEMPLATE_ORDER,
    TEMPLATES,
    TIME_STEP_MINUTES,
    Difficulty,
)
from caso_training.world.solver import solve
from caso_training.world.truth import (
    TruthTable,
    crime_fact_id,
    format_time,
    motive_fact_id,
    presence_fact_id,
)


def _clue_for(fact_id: str, clues: list[dict[str, Any]]) -> list[str]:
    return sorted(c["id"] for c in clues if fact_id in c["supports"])


def generate(seed: int) -> dict[str, Any]:
    """Return a CaseSpec v0.1 dict for ``seed``. Deterministic for a given seed."""
    rng = random.Random(seed)
    template = TEMPLATES[TEMPLATE_ORDER[rng.randrange(len(TEMPLATE_ORDER))]]
    difficulty = Difficulty(
        suspects=rng.randint(*SUSPECTS_RANGE),
        false_clues=rng.randint(*FALSE_CLUES_RANGE),
        extra_lies=rng.randint(*EXTRA_LIES_RANGE),
    )

    crime_room = rng.choice(template.crime_rooms)
    other_rooms = [r for r in ROOMS if r != crime_room]
    rooms = [crime_room, *rng.sample(other_rooms, rng.randint(*ROOMS_RANGE) - 1)]
    ids = rng.sample(NAMES, difficulty.suspects)
    culprit = rng.choice(ids)
    roles = rng.sample(template.roles, difficulty.suspects)
    crime_t = rng.randrange(CRIME_WINDOW_MINUTES[0], CRIME_WINDOW_MINUTES[1] + 1, TIME_STEP_MINUTES)

    characters: list[dict[str, Any]] = []
    for cid, role in zip(ids, roles, strict=True):
        has_motive = cid == culprit or rng.random() < 0.4
        characters.append(
            {
                "id": cid,
                "role": role,
                "secret": rng.choice(SECRETS) if rng.random() < 0.7 else None,
                "motive": rng.choice(MOTIVES) if has_motive else None,
            }
        )

    timeline: list[dict[str, str]] = []
    noise: list[tuple[str, str, int]] = []
    for cid in ids:
        if cid == culprit:
            anchor = (crime_t, crime_room, CRIME_ACTION_PREFIX + template.crime_action)
        else:
            alibi_room = rng.choice(rooms[1:])
            anchor = (
                crime_t - rng.randrange(10, 36, TIME_STEP_MINUTES),
                alibi_room,
                ALIBI_ACTION,
            )
        last_free = anchor[0] - 10
        slots = list(range(DAY_START_MINUTES, last_free + 1, TIME_STEP_MINUTES))
        for t in sorted(rng.sample(slots, rng.randint(0, 2))):
            room = rng.choice(rooms)
            noise.append((cid, room, t))
            timeline.append(
                {
                    "t": format_time(t),
                    "who": cid,
                    "where": room,
                    "action": rng.choice(NOISE_ACTIONS),
                }
            )
        timeline.append(
            {"t": format_time(anchor[0]), "who": cid, "where": anchor[1], "action": anchor[2]}
        )

    spec: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "seed": seed,
        "template": template.name,
        "setting": {"place": rng.choice(PLACES), "era": rng.choice(ERAS), "rooms": rooms},
        "victim_or_target": {
            "type": template.target_type,
            "name": template.target_name,
            "owner": template.owner,
        },
        "culprit": culprit,
        "characters": characters,
        "timeline": timeline,
        "facts": [],
        "planned_lies": [],
        "clues": [],
        "solution_path": ["placeholder"],
    }
    truth = TruthTable(spec)

    # Facts: the crime, where each character was at the crime time, each motive,
    # and the noise events that false clues will point at.
    facts: list[dict[str, Any]] = [
        {
            "id": crime_fact_id(crime_room, crime_t),
            "statement": f"o crime aconteceu em {crime_room} às {format_time(crime_t)}",
            "known_by": [culprit],
            "discoverable_via": [],
        }
    ]
    at_fact: dict[str, str] = {}
    for cid in ids:
        at_room = str(truth.presence(cid, crime_t))
        fid = presence_fact_id(cid, at_room, crime_t)
        at_fact[cid] = fid
        facts.append(
            {
                "id": fid,
                "statement": f"{cid} estava em {at_room} às {format_time(crime_t)}",
                "known_by": [cid],
                "discoverable_via": [],
            }
        )
    for c in characters:
        if c["motive"] is not None:
            facts.append(
                {
                    "id": motive_fact_id(c["id"]),
                    "statement": f"{c['id']} tinha motivo: {c['motive']}",
                    "known_by": [c["id"]],
                    "discoverable_via": [],
                }
            )
    picked_noise = rng.sample(noise, min(difficulty.false_clues, len(noise)))
    noise_fact: list[str] = []
    for who, room, t in picked_noise:
        fid = presence_fact_id(who, room, t)
        noise_fact.append(fid)
        facts.append(
            {
                "id": fid,
                "statement": f"{who} estava em {room} às {format_time(t)}",
                "known_by": [who],
                "discoverable_via": [],
            }
        )

    # Clues: physical evidence placed in rooms. Each supports one fact.
    clues: list[dict[str, Any]] = [
        {"id": "clue:scene", "where": crime_room, "supports": [facts[0]["id"]]},
        {"id": "clue:trace", "where": crime_room, "supports": [at_fact[culprit]]},
    ]
    for cid in ids:
        if cid != culprit:
            clues.append(
                {
                    "id": f"clue:alibi:{cid}",
                    "where": truth.presence(cid, crime_t) or crime_room,
                    "supports": [at_fact[cid]],
                }
            )
    for c in characters:
        if c["motive"] is not None:
            clues.append(
                {
                    "id": f"clue:motive:{c['id']}",
                    "where": rng.choice(rooms),
                    "supports": [motive_fact_id(c["id"])],
                }
            )
    for index, fid in enumerate(noise_fact, start=1):
        clues.append({"id": f"clue:false:{index}", "where": rng.choice(rooms), "supports": [fid]})

    for fact in facts:
        fact["discoverable_via"] = _clue_for(fact["id"], clues)

    # Planned lies: the culprit hides being at the scene; some innocents hide
    # where they were. Each lie is about a fact that has a clue, so it can be caught.
    lies: list[dict[str, str]] = [
        {"by": culprit, "about": at_fact[culprit], "reason": "esconder a presença na cena"}
    ]
    innocents = [cid for cid in ids if cid != culprit]
    for cid in rng.sample(innocents, min(difficulty.extra_lies, len(innocents))):
        lies.append({"by": cid, "about": at_fact[cid], "reason": "esconder onde estava"})

    spec["facts"] = facts
    spec["clues"] = clues
    spec["planned_lies"] = lies
    spec["solution_path"] = list(solve(spec).path)
    return spec
