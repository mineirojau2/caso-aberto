"""STUB CaseSpec used until the Phase 3 case generator lands.

It is a hand-written document that validates against schemas/case_spec.schema.json.
The only interface the rest of `mind` relies on is ``make_stub_case(seed) -> dict``;
the real generator must keep that shape so it can replace this module.
"""

from __future__ import annotations

import copy
from typing import Any

_STUB_CASE: dict[str, Any] = {
    "schema_version": "0.1",
    "seed": 0,
    "template": "theft",
    "setting": {
        "place": "Pensão Santa Clara",
        "era": "1958",
        "rooms": ["hall", "cozinha", "quarto_3", "jardim"],
    },
    "victim_or_target": {"type": "object", "name": "broche de esmeralda", "owner": "dona_lurdes"},
    "culprit": "seu_ary",
    "characters": [
        {"id": "seu_ary", "role": "hospede", "secret": "dívidas de jogo", "motive": "pagar agiota"},
        {"id": "celia", "role": "cozinheira", "secret": "namoro escondido", "motive": None},
        {"id": "lurdes", "role": "dona", "secret": None, "motive": None},
    ],
    "timeline": [
        {"t": "21:00", "who": "lurdes", "where": "hall", "action": "ouve barulho"},
        {"t": "21:10", "who": "seu_ary", "where": "quarto_3", "action": "entra"},
        {"t": "21:25", "who": "celia", "where": "jardim", "action": "encontra namorado"},
    ],
    "facts": [
        {
            "id": "f1",
            "statement": "seu_ary estava no quarto_3 às 21:10",
            "known_by": ["seu_ary", "celia"],
            "discoverable_via": ["clue_lama_sapato"],
        },
        {
            "id": "f2",
            "statement": "celia estava no jardim às 21:25",
            "known_by": ["celia"],
            "discoverable_via": ["clue_xicara"],
        },
    ],
    "planned_lies": [{"by": "celia", "about": "f2", "reason": "esconder namoro"}],
    "clues": [
        {"id": "clue_lama_sapato", "where": "quarto_3", "supports": ["f1"]},
        {"id": "clue_xicara", "where": "cozinha", "supports": ["f2"]},
    ],
    "solution_path": ["clue_lama_sapato", "f1"],
}


def make_stub_case(seed: int = 0) -> dict[str, Any]:
    """Return a fresh copy of the stub case. The seed is recorded but the stub is fixed."""
    case = copy.deepcopy(_STUB_CASE)
    case["seed"] = seed
    return case


def crime_fact_id(case: dict[str, Any]) -> str:
    """The fact the detective must learn to convict: the first fact on the solution path."""
    for entry in case["solution_path"]:
        if str(entry).startswith("f"):
            return str(entry)
    raise ValueError("solution_path has no fact to convict on")
