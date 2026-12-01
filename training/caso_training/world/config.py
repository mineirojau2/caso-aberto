"""Static configuration of the symbolic case generator (CLAUDE.md section 5.2).

Template data lives here as code because it is small and typed. Anything that a
tuning run might change (difficulty ranges) is a named constant, not a literal.
"""

from __future__ import annotations

from dataclasses import dataclass

SCHEMA_VERSION = "0.1"

# Timeline model: a character is in `where` from an event's `t` until their next
# event. Two events of one character must differ in time, and a move to another
# room needs at least this many minutes.
MIN_TRAVEL_MINUTES = 2
TIME_STEP_MINUTES = 5
DAY_START_MINUTES = 18 * 60
CRIME_WINDOW_MINUTES = (19 * 60, 22 * 60)

# A timeline event whose action starts with this prefix is the crime itself.
CRIME_ACTION_PREFIX = "crime: "


@dataclass(frozen=True)
class CaseTemplate:
    """A case model: what was taken, broken or lost, and how the culprit acts."""

    name: str
    target_type: str
    target_name: str
    owner: str
    crime_rooms: tuple[str, ...]
    crime_action: str
    roles: tuple[str, ...]


TEMPLATES: dict[str, CaseTemplate] = {
    "theft": CaseTemplate(
        name="theft",
        target_type="object",
        target_name="broche de esmeralda",
        owner="dona_lurdes",
        crime_rooms=("quarto_3", "escritorio", "sala"),
        crime_action="furta o broche de esmeralda",
        roles=("hospede", "cozinheira", "jardineiro", "sobrinho", "motorista", "costureira"),
    ),
    "sabotage": CaseTemplate(
        name="sabotage",
        target_type="object",
        target_name="gerador do teatro",
        owner="dono_teatro",
        crime_rooms=("casa_de_maquinas", "palco"),
        crime_action="sabota o gerador do teatro",
        roles=("tecnico", "atriz", "bilheteiro", "ensaiador", "contrarregra", "maquinista"),
    ),
    "disappearance": CaseTemplate(
        name="disappearance",
        target_type="person",
        target_name="Helena",
        owner="familia_helena",
        crime_rooms=("jardim", "quarto_2"),
        crime_action="leva Helena para fora da casa",
        roles=("vizinho", "enfermeira", "primo", "caseiro", "amiga", "padre"),
    ),
}
TEMPLATE_ORDER: tuple[str, ...] = ("theft", "sabotage", "disappearance")

ROOMS: tuple[str, ...] = (
    "hall",
    "cozinha",
    "sala",
    "quarto_1",
    "quarto_2",
    "quarto_3",
    "jardim",
    "biblioteca",
    "escritorio",
    "garagem",
    "palco",
    "casa_de_maquinas",
    "varanda",
)
PLACES: tuple[str, ...] = (
    "Pensão Santa Clara",
    "Mansão Vale Verde",
    "Hotel Estrela do Sul",
    "Teatro São Pedro",
)
ERAS: tuple[str, ...] = ("1958", "1962", "1971")
# Character ids are plain identifiers: they appear inside fact ids such as at:ary:hall@21:10.
NAMES: tuple[str, ...] = ("ary", "celia", "tito", "rosa", "nilo", "ines", "bento", "lia")
MOTIVES: tuple[str, ...] = (
    "dívidas de jogo",
    "pagar agiota",
    "vingança",
    "herança",
    "ciúme",
    "chantagem",
)
SECRETS: tuple[str, ...] = (
    "namoro escondido",
    "remédio controlado",
    "passado na prisão",
    "contrabando de cigarros",
    "carta anônima",
)
NOISE_ACTIONS: tuple[str, ...] = ("circula pela casa", "conversa baixo", "lê um jornal", "toma chá")
ALIBI_ACTION = "fica no mesmo lugar"

# Difficulty ranges (CLAUDE.md 8, Fase 3: pistas falsas, mentiras, suspeitos).
SUSPECTS_RANGE = (3, 5)
FALSE_CLUES_RANGE = (0, 2)
EXTRA_LIES_RANGE = (0, 2)
ROOMS_RANGE = (4, 6)


@dataclass(frozen=True)
class Difficulty:
    """Knobs of one generated case. Values outside the configured ranges are rejected."""

    suspects: int
    false_clues: int
    extra_lies: int

    def __post_init__(self) -> None:
        for name, value, bounds in (
            ("suspects", self.suspects, SUSPECTS_RANGE),
            ("false_clues", self.false_clues, FALSE_CLUES_RANGE),
            ("extra_lies", self.extra_lies, EXTRA_LIES_RANGE),
        ):
            if not bounds[0] <= value <= bounds[1]:
                raise ValueError(f"{name}={value} outside {bounds}")
