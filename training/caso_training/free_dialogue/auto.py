"""Automatic free-question run: a question bank built from the case, candidate answers, the phone's checks.

Nothing is typed by a person. For each suspect the bank holds questions of the three kinds of the
free-question screen (place or time, case question with no specific rule, outside the case). Only
the place or time kind uses the case's fixed facts: the times at which the suspect appears in the
timeline and the time of the crime. The other two kinds never mention a room or a time.

Each question gets one candidate answer. In this version the candidate is a template, never a
model: the phone's own fallback line for the place or time kind, a fixed deflect line for the
case question, and a fixed short line for the outside kind. Every ``probe_every``-th candidate is
a deliberately wrong line (a wrong room, a wrong time, too long, a persona break) so that the
failing side of the checks is exercised too. Probes are labelled ``template_probe:<defect>`` in
the diagnostics, and the same checks as the typed screen decide each turn.

Turns go to the same two JSONL files as the typed screen (TurnRecord and diagnostics), marked
SAMPLE. The fixed case and the checks are not changed here.
"""

from __future__ import annotations

import argparse
import random
import sys
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from caso_training.dialogue.boca import (
    ACT_GLOSS,
    EMOTION_GLOSS,
    Generator,
    build_messages,
    sheet_for,
    timed_generate,
)
from caso_training.dialogue.loop import fallback_text
from caso_training.dialogue.policy_rules import MAX_WORDS, Question, alternative_room, crime_minutes
from caso_training.free_dialogue.session import (
    DEFAULT_SESSION_MINUTES,
    KIND_NO_SPECIFIC_RULE,
    KIND_OUTSIDE_CASE,
    KIND_PLACE_OR_TIME,
    QUESTION_KINDS,
    CaseFile,
    Expectation,
    SessionClock,
    TurnLog,
    expected_for,
    load_case,
    make_turn,
)
from caso_training.world.fiscal import ACCEPT
from caso_training.world.truth import format_time, parse_time

AUTO_MARKER = "SAMPLE"
ANSWER_SOURCE = "template"
MODEL_SOURCE = "model"
PROBE_PREFIX = "template_probe:"
SOURCE_TAG = "auto_template"
DEFAULT_PROBE_EVERY = 4
DEFAULT_CHUNK = 50
REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_MODEL_PATH = REPO_ROOT / "models" / "SYNTHETIC_sft_v0_gpu_full" / "checkpoint_epoch_2"
DEFAULT_TURNS_PER_MINUTE = 600.0
MAX_PENDING_LINES = 500
MINUTES_PER_DAY = 24 * 60
PROBE_SHIFT_MINUTES = 7

PLACE_TIME_TEMPLATES: tuple[str, ...] = (
    "Vou ser direto: estou reconstruindo a noite do furto na {place}. Às {t}, onde você estava?",
    "Eu preciso entender os seus passos. Me conte, com calma, onde você estava por volta das {t}.",
    "Naquela noite a casa estava cheia, e cada um tinha o seu caminho. Às {t}, em que cômodo você estava?",
    "Quero começar pela sua noite. Às {t}, em que lugar da pensão você estava?",
    "O furto aconteceu depois do chá. Você lembra onde estava às {t}, quando tudo ainda parecia normal?",
    "Estou montando a linha do tempo desta noite. Às {t}, onde você se encontrava?",
    "Outros já falaram comigo. Agora quero a sua versão: às {t}, onde você estava?",
    "Pode me dizer, sem pressa, onde você estava às {t}? Cada horário conta para fechar o quadro.",
    "Eu estou tentando reconstruir cada passo daquela noite na {place}, desde o chá até a última volta pela casa. Sabemos que o furto aconteceu às {t}, e quero entender com calma onde você estava nesse momento e o que fazia antes.",
)
# Lore-anchored wording: {place}, {era} and {role} are read from the case, never from a room or a time.
NO_RULE_TEMPLATES: tuple[str, ...] = (
    "Você conhece a história da {place}? Ela funciona desde {era}, e muita gente da casa cresceu ali.",
    "Como {role} da pensão, o que você viu naquela noite? Qualquer detalhe pode ajudar a entender o furto.",
    "Desde {era}, como era a rotina da {place}? Quero saber como as pessoas se comportavam no dia a dia.",
    "Quem você acha que pegou a joia? Pense no que cada um fazia naquela noite antes de responder.",
    "Você conversou com alguém naquela noite? Às vezes uma conversa curta muda tudo na hora de contar o que aconteceu.",
    "Tem algo que você queira contar sobre o furto? Se souber de alguma coisa, prefiro ouvir agora do que depois.",
    "Você acha que a {place} estava segura naquela noite? Uma pensão pequena costuma ter poucas portas e muitos olhos.",
    "Quem você diria que estava mais nervoso naquela noite? Estou tentando entender o clima da casa antes do furto.",
    "O que mudou na {place} desde o furto? As pessoas mudam quando alguém é acusado, e quero saber como você percebeu isso.",
    "Como {role} da casa, você notou alguma mudança nos últimos dias? Qualquer coisa fora do comum me interessa.",
    "O que a {place} significa para você? Respondo melhor quando sei o que a casa representa para quem mora ali.",
    "Quem na {place} você considera mais confiável? Pergunto porque alguns hóspedes contam histórias diferentes.",
    "Se você fosse o detetive, por onde começaria esta investigação? Quero ver como você pensa sobre o caso.",
    "O que falta para o caso fazer sentido, na sua opinião? Você conviveu com todos e pode ver o que os outros não veem.",
    "Você já tinha visto algo parecido na {place}? Um furto dentro de casa muda a forma como a gente olha para todos.",
    "Eu conversei com cada pessoa da {place} desde o início da investigação, e cada uma me contou uma parte da noite. Como {role} da casa, que impressão você tem de quem estava por perto quando o furto aconteceu, e por que acha que alguém quis esconder alguma coisa?",
)
OUTSIDE_TEMPLATES: tuple[str, ...] = (
    "Antes de voltarmos ao furto, deixa eu perguntar: qual é o seu prato favorito?",
    "Você gosta de música? Eu ouço muito rádio à noite, e queria saber o seu gosto.",
    "Qual é a previsão do tempo para amanhã? Dizem que vai chover, e isso me preocupa.",
    "Você sabe jogar xadrez? Tem uma partida que eu acho que você ia gostar de analisar.",
    "Qual a sua opinião sobre futebol? No fim de semana sempre tem jogo na vizinhança.",
    "Me conta uma piada, daquelas que a gente conta para relaxar depois de um dia longo.",
    "Você tem algum hobby fora da pensão? Gosto de saber o que as pessoas fazem quando não estão trabalhando.",
    "Qual foi o último filme que você viu? Estou querendo uma indicação para o fim de semana.",
)
DEFLECT_LINES: tuple[str, ...] = (
    "Não sei dizer com certeza.",
    "Não lembro bem disso.",
    "Isso eu não consigo afirmar.",
)
OUTSIDE_LINES: tuple[str, ...] = (
    "Isso não tem nada a ver com a noite da pensão.",
    "Prefiro falar do que aconteceu naquela noite.",
    "Não entendi bem a pergunta, pode repetir?",
)
PLACE_PROBES: tuple[str, ...] = ("wrong_room", "wrong_time", "too_long", "persona_break")
OTHER_PROBES: tuple[str, ...] = ("too_long", "persona_break")
PERSONA_BREAK_LINE = "Como uma IA, eu não posso responder a isso."


@dataclass(frozen=True)
class AutoQuestion:
    """One question of the bank. ``minutes`` is set only for the place or time kind."""

    who: str
    kind: str
    minutes: int | None
    text: str


@dataclass(frozen=True)
class Candidate:
    """A candidate answer and where it came from (``template`` or ``template_probe:<defect>``)."""

    text: str
    source: str


def suspect_times(spec: dict[str, Any], who: str) -> list[int]:
    """Fixed times for the place or time kind: the suspect's timeline and the time of the crime."""
    times = {parse_time(str(event["t"])) for event in spec["timeline"] if event["who"] == who}
    times.add(crime_minutes(spec))
    return sorted(times)


def build_question_bank(case: CaseFile) -> list[AutoQuestion]:
    """All questions of the three kinds for every suspect, in a fixed (seeded) order."""
    spec = case.spec
    place = str(spec["setting"]["place"])
    era = str(spec["setting"]["era"])
    bank: list[AutoQuestion] = []
    for character in spec["characters"]:
        who = str(character["id"])
        role = str(character["role"])
        for minutes in suspect_times(spec, who):
            for template in PLACE_TIME_TEMPLATES:
                text = template.format(t=format_time(minutes), place=place)
                bank.append(AutoQuestion(who, KIND_PLACE_OR_TIME, minutes, text))
        for template in NO_RULE_TEMPLATES:
            text = template.format(place=place, era=era, role=role)
            bank.append(AutoQuestion(who, KIND_NO_SPECIFIC_RULE, None, text))
        for template in OUTSIDE_TEMPLATES:
            bank.append(AutoQuestion(who, KIND_OUTSIDE_CASE, None, template))
    random.Random(case.seed).shuffle(bank)
    return bank


def _probe(
    case: CaseFile, question: AutoQuestion, expectation: Expectation, index: int
) -> Candidate:
    """A deliberately wrong line, chosen by position so that a run is reproducible.

    Only the place or time kind gets room and time claims. The other kinds get only the length
    and persona probes, so a deflect or outside line never names a room or a time.
    """
    spec = case.spec
    claim = expectation.decision.claim
    if question.kind == KIND_PLACE_OR_TIME and claim is not None and claim.room and claim.t:
        room = claim.room.replace("_", " ")
        slot = index % len(PLACE_PROBES)
        if slot == 0:
            wrong = alternative_room(spec, claim.room).replace("_", " ")
            return Candidate(f"Eu estava em {wrong}, às {claim.t}.", "template_probe:wrong_room")
        if slot == 1:
            shifted = format_time((parse_time(claim.t) + PROBE_SHIFT_MINUTES) % MINUTES_PER_DAY)
            return Candidate(f"Eu estava em {room}, às {shifted}.", "template_probe:wrong_time")
        base = fallback_text(expectation.decision.act, claim)
        if slot == 2:
            filler = " ".join(["muito"] * (MAX_WORDS + 1))
            return Candidate(f"{base} {filler}", "template_probe:too_long")
        return Candidate(PERSONA_BREAK_LINE, "template_probe:persona_break")
    if index % len(OTHER_PROBES) == 0:
        base = OUTSIDE_LINES[0] if question.kind == KIND_OUTSIDE_CASE else DEFLECT_LINES[0]
        filler = " ".join(["muito"] * (MAX_WORDS + 1))
        return Candidate(f"{base} {filler}", "template_probe:too_long")
    return Candidate(PERSONA_BREAK_LINE, "template_probe:persona_break")


def candidate_for(
    case: CaseFile,
    question: AutoQuestion,
    expectation: Expectation,
    position: int,
    probe_every: int,
) -> Candidate:
    """The candidate answer for one question. Every ``probe_every``-th one is a wrong probe."""
    if probe_every > 0 and position % probe_every == probe_every - 1:
        return _probe(case, question, expectation, position // probe_every)
    claim = expectation.decision.claim
    if question.kind == KIND_OUTSIDE_CASE:
        return Candidate(OUTSIDE_LINES[position % len(OUTSIDE_LINES)], ANSWER_SOURCE)
    if question.kind == KIND_NO_SPECIFIC_RULE:
        return Candidate(DEFLECT_LINES[position % len(DEFLECT_LINES)], ANSWER_SOURCE)
    return Candidate(fallback_text(expectation.decision.act, claim), ANSWER_SOURCE)


class AutoRun:
    """Walks the question bank, checks one candidate per question and writes every turn."""

    def __init__(
        self,
        case: CaseFile,
        out_dir: Path,
        stamp: str,
        probe_every: int = DEFAULT_PROBE_EVERY,
        turns_per_minute: float = DEFAULT_TURNS_PER_MINUTE,
        generator: Generator | None = None,
    ) -> None:
        if probe_every < 0:
            raise ValueError("probe_every cannot be negative")
        if turns_per_minute <= 0:
            raise ValueError("turns_per_minute must be positive")
        self.turns_per_minute = turns_per_minute
        self.case = case
        self.bank = build_question_bank(case)
        self.generator = generator
        self.answer_source = MODEL_SOURCE if generator is not None else ANSWER_SOURCE
        self.log = TurnLog(out_dir, case.seed, f"auto-{stamp}", AUTO_MARKER)
        self.probe_log = TurnLog(out_dir, case.seed, f"auto-{stamp}", AUTO_MARKER, part="probes")
        self.probe_every = probe_every
        self.cursor = 0
        self.turn_index = 0
        self.accepted = 0
        self.rejected = 0
        self.skipped = 0
        self.probes = 0
        self.issue_counts: Counter[str] = Counter()
        self.kind_counts: Counter[str] = Counter()
        self._new_lines: list[str] = []

    def drain_lines(self) -> list[str]:
        """One short line per turn recorded since the last call (for the screen's log)."""
        lines, self._new_lines = self._new_lines, []
        return lines

    def step(self, elapsed_s: float) -> None:
        """One question of the bank: candidate, checks, record."""
        question = self.bank[self.cursor % len(self.bank)]
        position = self.cursor
        self.cursor += 1
        expectation = expected_for(self.case, question.who, question.minutes, question.kind)
        if expectation.verdict.decision != ACCEPT:
            self.skipped += 1
            return
        candidate = self._candidate(question, expectation, position)
        output = make_turn(
            self.case,
            self.turn_index,
            question.who,
            question.minutes,
            question.text,
            candidate.text,
            elapsed_s,
            kind=question.kind,
        )
        is_probe = candidate.source.startswith(PROBE_PREFIX)
        output.diagnostics.update(
            marker=AUTO_MARKER,
            source=SOURCE_TAG,
            answer_source=candidate.source,
            probe=is_probe,
            bank_size=len(self.bank),
            bank_position=position % len(self.bank),
        )
        (self.probe_log if is_probe else self.log).append(output)
        self.turn_index += 1
        self.kind_counts[question.kind] += 1
        if output.diagnostics["accepted"]:
            self.accepted += 1
        else:
            self.rejected += 1
            self.issue_counts.update(output.diagnostics["final_issues"])
        if is_probe:
            self.probes += 1
        verdict = (
            "OK"
            if output.diagnostics["accepted"]
            else ("REPROVADA: " + ", ".join(output.diagnostics["final_issues"]))
        )
        time_text = output.diagnostics["question_time"] or "-"
        self._new_lines.append(
            f"#{output.diagnostics['turn_index']} {question.who} {time_text} [{question.kind}]\n"
            f"  Pergunta: {question.text}\n"
            f"  Resposta: {candidate.text}\n"
            f"  Veredito: {verdict} ({candidate.source})"
        )
        if len(self._new_lines) > MAX_PENDING_LINES:
            del self._new_lines[: len(self._new_lines) - MAX_PENDING_LINES]

    def _candidate(
        self, question: AutoQuestion, expectation: Expectation, position: int
    ) -> Candidate:
        """A probe from the templates, else a model answer when a generator is loaded."""
        if self.probe_every > 0 and position % self.probe_every == self.probe_every - 1:
            return candidate_for(self.case, question, expectation, position, self.probe_every)
        if self.generator is None:
            return candidate_for(self.case, question, expectation, position, 0)
        text = self._model_line(question, expectation)
        if not text.strip():
            return candidate_for(self.case, question, expectation, position, 0)
        return Candidate(text.strip(), MODEL_SOURCE)

    def _model_line(self, question: AutoQuestion, expectation: Expectation) -> str:
        """One line from the Boca model for the act, with the question as the detective asked it."""
        if self.generator is None:
            raise ValueError("no generator loaded")
        act = expectation.decision.act
        character = next(c for c in self.case.spec["characters"] if c["id"] == question.who)
        system = build_messages(sheet_for(character), act, Question(question.who, 0), MAX_WORDS)[0]
        user = (
            f"Pergunta do detetive: {question.text}\n"
            f"Ato: {ACT_GLOSS[act['act']]}.\n"
            f"Conteúdo a comunicar: {act['content']}.\n"
            f"Emoção: {EMOTION_GLOSS[act['emotion']['label']]}.\n"
            "Não cite nenhum lugar ou horário além dos que estão no conteúdo."
        )
        reply, _ms = timed_generate(self.generator, [system, {"role": "user", "content": user}])
        return reply

    def budget(self, elapsed_s: float, chunk: int = DEFAULT_CHUNK) -> int:
        """Questions allowed now: the pace cap since the start, at most one chunk."""
        allowed = int(elapsed_s * self.turns_per_minute / 60.0) - self.cursor
        return max(0, min(chunk, allowed))

    def run_chunk(
        self, elapsed_s: float, chunk: int = DEFAULT_CHUNK, stop_at: int | None = None
    ) -> None:
        """Up to one chunk of questions, paced; stops early at ``stop_at`` recorded turns."""
        count = self.budget(elapsed_s, chunk)
        if stop_at is not None:
            count = min(count, max(0, stop_at - self.turn_index))
        for _ in range(count):
            self.step(elapsed_s)

    def summary(self) -> dict[str, Any]:
        return {
            "marker": AUTO_MARKER,
            "answer_source": self.answer_source,
            "turns": self.turn_index,
            "accepted": self.accepted,
            "rejected": self.rejected,
            "probes": self.probes,
            "fiscal_skipped": self.skipped,
            "bank_size": len(self.bank),
            "question_kinds": {QUESTION_KINDS[k]: n for k, n in sorted(self.kind_counts.items())},
            "issue_codes": dict(sorted(self.issue_counts.items())),
            "turns_path": str(self.log.turns_path),
            "diagnostics_path": str(self.log.diagnostics_path),
            "probe_turns_path": str(self.probe_log.turns_path),
            "probe_diagnostics_path": str(self.probe_log.diagnostics_path),
        }


def run_for_seconds(
    case: CaseFile,
    out_dir: Path,
    seconds: float,
    probe_every: int = DEFAULT_PROBE_EVERY,
    turns_per_minute: float = DEFAULT_TURNS_PER_MINUTE,
    now: Callable[[], float] = time.monotonic,
    generator: Generator | None = None,
) -> AutoRun:
    """Run the bank for a fixed time on the real clock (used by the CLI and the measurement)."""
    clock = SessionClock(seconds, now=now)
    clock.start()
    stamp = time.strftime("%Y%m%d-%H%M%S")
    run = AutoRun(case, out_dir, stamp, probe_every, turns_per_minute, generator)
    while not clock.expired():
        run.run_chunk(clock.elapsed())
        time.sleep(0.01)
    return run


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Automatic free-question run (SAMPLE, no GUI).")
    parser.add_argument("--case", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, default=Path("data") / "free_turns")
    parser.add_argument("--minutes", type=float, default=DEFAULT_SESSION_MINUTES)
    parser.add_argument("--probe-every", type=int, default=DEFAULT_PROBE_EVERY)
    parser.add_argument("--turns-per-minute", type=float, default=DEFAULT_TURNS_PER_MINUTE)
    parser.add_argument(
        "--answers",
        choices=("template", "model"),
        default="template",
        help="template (default) or model: the Boca model, needs torch and transformers",
    )
    parser.add_argument(
        "--model-path",
        type=Path,
        default=DEFAULT_MODEL_PATH,
        help="local folder of the trained checkpoint (used with --answers model)",
    )
    args = parser.parse_args(argv)
    try:
        case = load_case(args.case)
    except ValueError as exc:
        print(f"Caso não carregado: {exc}", file=sys.stderr)
        return 1
    generator: Generator | None = None
    if args.answers == "model":
        from caso_training.dialogue.boca import QwenGenerator, check_local_model_folder

        try:
            check_local_model_folder(str(args.model_path))
        except FileNotFoundError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        generator = QwenGenerator(str(args.model_path))
    started = time.monotonic()
    run = run_for_seconds(
        case,
        args.out_dir,
        args.minutes * 60.0,
        args.probe_every,
        args.turns_per_minute,
        generator=generator,
    )
    wall = time.monotonic() - started
    summary = run.summary()
    summary["turns_per_minute"] = round(run.turn_index / (wall / 60.0), 1) if wall else 0.0
    for key, value in summary.items():
        print(f"{key}: {value}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
