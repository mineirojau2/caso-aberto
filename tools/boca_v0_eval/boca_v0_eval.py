"""Boca v0 answers on the fixed 200-pair sample, with the same checks as checks_trained/base.

Boca v0 is Qwen/Qwen2.5-0.5B-Instruct (revision pinned), fp32 on CPU, greedy, with the
structured prompt of the Phase 4 text loop (build_messages in
training/caso_training/dialogue/boca.py, mind-learner-device-screen branch, commit d2b9a62).
The prompt code below is copied from there, because this branch does not have it.

Inputs (read only):
- validation_chat.jsonl: system, user and reference reply of each pair (what the SFT eval reads).
- the split validation file (train_combined_..._.validation.jsonl): the structured act, emotion
  and speaker of each pair, joined by pair_id. validation_chat has no act field.
- sample_ids.jsonl: the fixed 200 pairs (seed 20261203).
Outputs: replies_boca_v0.jsonl and checks_boca_v0.jsonl in the eval folder.

Nothing here runs at import time. Torch and transformers load only when a run starts.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable

# ---- same constants as eval_sft_validation.py (checks_trained / checks_base) ----
SEED = 20261203
N_SAMPLE = 200
MAX_NEW = 120  # the eval harness value, so truncation rates compare with trained and base
EXPECTED_VAL_PAIRS = 1238

# ---- Boca v0 model, pinned as in boca.py ----
MODEL_ID = "Qwen/Qwen2.5-0.5B-Instruct"
MODEL_REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"
# MAX_WORDS in policy_rules.py: the value the text loop passes to build_messages.
BOCA_MAX_WORDS = 30

OUT_DIR_NAME = "models/eval_SYNTHETIC_sft_combined_split_v0"
SAMPLE_FILE = "sample_ids.jsonl"
REPLIES_FILE = "replies_boca_v0.jsonl"
CHECKS_FILE = "checks_boca_v0.jsonl"
VAL_FILE = "validation_chat.jsonl"  # models/SYNTHETIC_sft_combined_split_v0/data/
STRUCT_FILE = "train_combined_seeds0_to_100500.validation.jsonl"  # split_by_case_seed20261203/

# ---- prompt code copied from dialogue/boca.py (d2b9a62) ----
ACT_GLOSS = {
    "reveal": "responda à pergunta com a informação do conteúdo, sem rodeios",
    "deny": "negue a acusação e diga apenas a versão do conteúdo",
    "deflect": "desconverse, sem dar nenhum lugar nem horário",
    "omit": "não dê a informação",
    "get_angry": "demonstre irritação",
    "concede": "admita o que foi dito",
}
EMOTION_GLOSS = {
    "neutral": "neutra",
    "nervous": "nervosa",
    "angry": "irritada",
    "calm": "calma",
    "sad": "triste",
    "amused": "divertida",
}


def sheet_for(character: dict[str, Any]) -> dict[str, Any]:
    """CharacterSheet (schema 0.1) from the character id and role, as in boca.py."""
    cid = str(character["id"])
    role = str(character["role"])
    return {
        "schema_version": "0.1",
        "id": cid,
        "name": cid.replace("_", " ").title(),
        "personality": [f"{role} de uma pensão de 1958", "reservada", "educada"],
        "speech_style": ["frases curtas", "tom de conversa do dia a dia"],
        "voice": {"voice_id": f"placeholder_{cid}"},
        "secrets": [],
        "tells": [],
    }


def build_messages(
    sheet: dict[str, Any], act: dict[str, Any], question_text: str, max_words: int
) -> list[dict[str, str]]:
    """Chat messages (system + user) for one line of dialogue, as in boca.py."""
    emotion = act["emotion"]
    system = (
        f"Você é {sheet['name']}, {sheet['personality'][0]}. "
        f"Personalidade: {', '.join(sheet['personality'][1:])}. "
        f"Estilo de fala: {', '.join(sheet['speech_style'])}. "
        f"Fale em português do Brasil, em uma ou duas frases, com no máximo {max_words} palavras. "
        "Responda apenas com a fala do personagem, sem aspas, sem explicações e sem comentar "
        "que é uma IA."
    )
    user = (
        f"Pergunta do detetive: {question_text}\n"
        f"Ato: {ACT_GLOSS[act['act']]}.\n"
        f"Conteúdo a comunicar: {act['content']}.\n"
        f"Emoção: {EMOTION_GLOSS[emotion['label']]}.\n"
        "Não cite nenhum lugar ou horário além dos que estão no conteúdo."
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


# ---- reading the pairs ----
# The pair does not store the character's role field, so the role is read from the
# system prompt ("Você é Lia, motorista na Pensão Santa Clara."). Preflight checks this for
# all 200 sample pairs before a run is allowed.
ROLE_RE = re.compile(r"Você é [^,]+, ([^.]+?) (?:na|no|em|da|do|de) ")
QUESTION_RE = re.compile(r"^Pergunta do detetive: (.+)$", re.M)


@dataclass(frozen=True)
class Prepared:
    pair_id: str
    case: str
    speaker: str
    role: str
    act: dict[str, Any]
    question: str
    reference: str


def load_structured(struct_path: Path) -> dict[str, dict[str, Any]]:
    """Split validation records by pair_id: they carry the act, emotion and speaker."""
    out: dict[str, dict[str, Any]] = {}
    for line in struct_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            out[r["pair_id"]] = r
    return out


def prepare(rec: dict[str, Any], struct: dict[str, Any]) -> Prepared:
    """Boca v0 inputs for one pair: chat record for the text, structured record for the act.

    Raises ValueError if a field is missing or the two records are not the same pair.
    """
    if struct.get("pair_id") != rec["pair_id"]:
        raise ValueError(f"{rec['pair_id']}: structured record is {struct.get('pair_id')}")
    msgs = rec["messages"]
    # validation_chat.jsonl ends with the assistant reply, as eval_sft_validation.py expects.
    # The other split file (train_combined ... .validation.jsonl) has no reply in messages.
    if msgs[-1]["role"] != "assistant":
        raise ValueError(f"{rec['pair_id']}: formato não é o de validation_chat (sem resposta do assistente no fim)")
    system = msgs[0]["content"]
    user = next((m["content"] for m in reversed(msgs[:-1]) if m["role"] == "user"), "")
    role_m = ROLE_RE.search(system)
    if not role_m:
        raise ValueError(f"{rec['pair_id']}: role not found in system prompt")
    q_m = QUESTION_RE.search(user)
    if not q_m:
        raise ValueError(f"{rec['pair_id']}: detective question not found")
    if user != struct["messages"][1]["content"]:
        raise ValueError(f"{rec['pair_id']}: user message differs from the structured record")
    act = struct["act"]
    if act["act"] not in ACT_GLOSS:
        raise ValueError(f"{rec['pair_id']}: unknown act {act['act']!r}")
    if act["emotion"]["label"] not in EMOTION_GLOSS:
        raise ValueError(f"{rec['pair_id']}: unknown emotion {act['emotion']['label']!r}")
    return Prepared(
        pair_id=rec["pair_id"],
        case=rec["pair_id"].rsplit("-", 1)[0],
        speaker=str(struct["speaker"]),
        role=role_m.group(1).strip(),
        act=act,
        question=q_m.group(1).strip(),
        reference=rec["messages"][-1]["content"],
    )


def boca_messages(p: Prepared) -> list[dict[str, str]]:
    sheet = sheet_for({"id": p.speaker, "role": p.role})
    return build_messages(sheet, p.act, p.question, BOCA_MAX_WORDS)


# ---- checks: copied from eval_sft_validation.py, section 4 ----
PLACE_RE = re.compile(r"Estamos (?:na|no|em|nas|nos) (.+?), em (\d{4})")
ADDR_TU = re.compile(r"\b(tu|você|vc|contigo|teu|tua|teus|tuas)\b", re.I)
VOCATIVE = re.compile(r"(?:^|[,;:!?.]\s*)senhor\b", re.I | re.M)
ADDR_O = re.compile(r"\b(?:o|ao)\s+senhor\b", re.I)
END_OK = re.compile(r"[.!?…\"')]\s*$")
CHECK_KEYS = [
    "empty", "truncated", "room_mismatch", "time_mismatch", "detective_tu_voce",
    "vocative_senhor", "addr_o_senhor_info", "duplicate_lines", "over_60_words_info",
    "over_3_sentences_info",
]


def venues_of(recs: Iterable[dict[str, Any]]) -> set[str]:
    venues: set[str] = set()
    for r in recs:
        m = PLACE_RE.search(r["messages"][0]["content"])
        if m:
            venues.add(m.group(1).strip())
    return venues


def scene(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    m = PLACE_RE.search(rec["messages"][0]["content"])
    return (m.group(1).strip(), m.group(2)) if m else (None, None)


def checks(row: dict[str, Any], rec: dict[str, Any], venues: set[str]) -> dict[str, Any]:
    reply = row["reply"]
    place, year = scene(rec)
    res: dict[str, Any] = {}
    res["empty"] = reply == ""
    res["truncated"] = bool(row["hit_max_tokens"]) or (reply != "" and not END_OK.search(reply))
    bad_place = False
    for v in venues:
        if v == place or v in place or place in v:
            continue
        if re.search(r"\b" + re.escape(v) + r"\b", reply, re.I):
            bad_place = True
            break
    res["room_mismatch"] = bad_place
    years = re.findall(r"\b(18\d\d|19\d\d|20\d\d)\b", reply)
    res["time_mismatch"] = any(y != year for y in years)
    res["detective_tu_voce"] = bool(ADDR_TU.search(reply))
    res["vocative_senhor"] = bool(VOCATIVE.search(reply))
    res["addr_o_senhor_info"] = bool(ADDR_O.search(reply))
    lines = [re.sub(r"\s+", " ", x).strip().lower() for x in re.split(r"[\n.!?]+", reply) if x.strip()]
    words = re.findall(r"\w+", reply.lower())
    grams = [tuple(words[j:j + 6]) for j in range(len(words) - 5)]
    res["duplicate_lines"] = len(lines) != len(set(lines)) or len(grams) != len(set(grams))
    res["over_60_words_info"] = len(words) > 60
    res["over_3_sentences_info"] = len([x for x in re.split(r"[.!?]+", reply) if x.strip()]) > 3
    res["words"] = len(words)
    return res


# ---- files ----
def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_validation(val_path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in val_path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_sample(sample_path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in sample_path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sample_records(recs: list[dict[str, Any]], sample: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The sample rows, checked: each row index must point at the pair_id written in the sample."""
    out = []
    for s in sample:
        i = int(s["row"])
        if i >= len(recs) or recs[i]["pair_id"] != s["pair_id"]:
            raise ValueError(f"sample row {i} does not match pair {s['pair_id']}")
        out.append(recs[i])
    return out


# ---- preflight: read only, nothing is loaded or run ----
@dataclass(frozen=True)
class Item:
    name: str
    ok: bool
    detail: str
    blocking: bool = True


def hf_cache_snapshot(model_id: str, revision: str) -> Path | None:
    """Local Hugging Face cache folder for this model and revision, if it is there."""
    import os

    hub = Path(os.environ.get("HF_HUB_CACHE") or Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface")) / "hub")
    snap = hub / ("models--" + model_id.replace("/", "--")) / "snapshots" / revision
    if (snap / "model.safetensors").exists() or (snap / "config.json").exists():
        return snap
    return None


def preflight(root: Path, val_path: Path, struct_path: Path, out_dir: Path) -> list[Item]:
    items: list[Item] = []
    sample_path = out_dir / SAMPLE_FILE

    if val_path.exists():
        recs = load_validation(val_path)
        items.append(Item("Arquivo de validação", len(recs) == EXPECTED_VAL_PAIRS,
                          f"{val_path.name}: {len(recs)} pares, sha256 {sha256_of(val_path)[:12]}"))
    else:
        recs = []
        items.append(Item("Arquivo de validação", False, f"não encontrado: {val_path}"))

    if sample_path.exists():
        sample = load_sample(sample_path)
        cases = {s["case"] for s in sample}
        items.append(Item("Amostra fixa", len(sample) == N_SAMPLE and len(cases) == N_SAMPLE,
                          f"{sample_path.name}: {len(sample)} pares, {len(cases)} casos"))
    else:
        sample = []
        items.append(Item("Amostra fixa", False, f"não encontrada: {sample_path}"))

    structs: dict[str, dict[str, Any]] = {}
    if struct_path.exists():
        structs = load_structured(struct_path)
        same = bool(recs) and {r["pair_id"] for r in recs} == set(structs)
        items.append(Item("Arquivo estruturado (ato, emoção, falante)", same and len(structs) == EXPECTED_VAL_PAIRS,
                          f"{struct_path.name}: {len(structs)} pares; ids iguais ao de validação: {same}"))
    else:
        items.append(Item("Arquivo estruturado (ato, emoção, falante)", False, f"não encontrado: {struct_path}"))

    if recs and sample and structs:
        try:
            picked = sample_records(recs, sample)
            items.append(Item("Pares da amostra no arquivo", True, f"{len(picked)} pares batem com as linhas"))
            bad: list[str] = []
            roles: set[str] = set()
            for rec in picked:
                try:
                    p = prepare(rec, structs[rec["pair_id"]])
                    roles.add(p.role)
                except (ValueError, KeyError) as exc:
                    bad.append(str(exc))
            items.append(Item("Entradas da Boca (papel, pergunta, ato, emoção)", not bad,
                              f"{len(picked) - len(bad)} de {len(picked)} ok; papéis: {', '.join(sorted(roles)) or '-'}"
                              + (f"; primeiros erros: {bad[:3]}" if bad else "")))
        except ValueError as exc:
            items.append(Item("Pares da amostra no arquivo", False, str(exc)))

    if recs:
        venues_n = len(venues_of(recs))
        items.append(Item("Lugares da cena para a checagem", venues_n > 0, f"{venues_n} lugares"))

    snap = hf_cache_snapshot(MODEL_ID, MODEL_REVISION)
    items.append(Item("Modelo Boca v0 no cache local", snap is not None,
                      f"{MODEL_ID}@{MODEL_REVISION[:7]}: " + (str(snap) if snap else
                      "não está no cache; a geração vai baixar a revisão fixa do Hugging Face"),
                      blocking=False))

    for mod in ("torch", "transformers"):
        found = importlib.util.find_spec(mod) is not None
        items.append(Item(f"Biblioteca {mod}", found, "instalada" if found else "não instalada"))

    existing = out_dir / CHECKS_FILE
    items.append(Item("Saída", True,
                      f"{out_dir}" + (f"; {CHECKS_FILE} já existe e será substituído" if existing.exists() else ""),
                      blocking=False))
    return items


def can_start(items: list[Item]) -> bool:
    return all(i.ok for i in items if i.blocking)


# ---- generation ----
class QwenFp32Generator:
    """Boca v0 as in boca.py: transformers, fp32, CPU, greedy. Torch loads here, not at import."""

    name = f"{MODEL_ID}@{MODEL_REVISION[:7]} (transformers fp32, CPU, greedy)"

    def __init__(self, model_id: str = MODEL_ID, revision: str = MODEL_REVISION) -> None:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self._torch = torch
        self._tok = AutoTokenizer.from_pretrained(model_id, revision=revision)
        self._model = AutoModelForCausalLM.from_pretrained(model_id, revision=revision, torch_dtype=torch.float32)
        self._model.eval()

    def generate(self, messages: list[dict[str, str]], max_new_tokens: int) -> tuple[str, int, bool]:
        """Reply, number of new tokens, and whether the model stopped on its own (EOS)."""
        tok = self._tok
        text = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = tok(text, return_tensors="pt", add_special_tokens=False)
        with self._torch.no_grad():
            out = self._model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id,
                eos_token_id=tok.eos_token_id,
            )
        new = out[0, inputs["input_ids"].shape[1]:]
        hit_eos = bool(new.numel() and new[-1].item() == tok.eos_token_id)
        reply = str(tok.decode(new, skip_special_tokens=True)).strip()
        return reply, int(new.numel()), hit_eos


def run(
    val_path: Path,
    struct_path: Path,
    out_dir: Path,
    generator: Any,
    progress: Callable[[str], None] = lambda _msg: None,
) -> dict[str, Any]:
    """Generate Boca v0 replies for the sample and write replies and checks. Returns a summary."""
    recs = load_validation(val_path)
    structs = load_structured(struct_path)
    sample = load_sample(out_dir / SAMPLE_FILE)
    picked = sample_records(recs, sample)
    venues = venues_of(recs)
    out_dir.mkdir(parents=True, exist_ok=True)

    replies: list[dict[str, Any]] = []
    started = time.perf_counter()
    for k, rec in enumerate(picked, start=1):
        p = prepare(rec, structs[rec["pair_id"]])
        reply, n_new, hit_eos = generator.generate(boca_messages(p), MAX_NEW)
        replies.append({
            "pair_id": p.pair_id,
            "case": p.case,
            "player": p.question,
            "reply": reply,
            "n_new_tokens": n_new,
            "hit_max_tokens": (not hit_eos) and n_new >= MAX_NEW,
            "reference": p.reference,
        })
        progress(f"Boca v0 {k} / {len(picked)}")

    rep_path = out_dir / REPLIES_FILE
    with rep_path.open("w", encoding="utf-8") as fh:
        for row in replies:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    rec_by_id = {r["pair_id"]: r for r in picked}
    counts = {k: 0 for k in CHECK_KEYS}
    words_total = 0
    chk_path = out_dir / CHECKS_FILE
    with chk_path.open("w", encoding="utf-8") as fh:
        for row in replies:
            c = checks(row, rec_by_id[row["pair_id"]], venues)
            for k in CHECK_KEYS:
                counts[k] += int(bool(c[k]))
            words_total += c["words"]
            fh.write(json.dumps({"pair_id": row["pair_id"], **c}, ensure_ascii=False) + "\n")

    n = len(replies)
    return {
        "sample_size": n,
        "counts": counts,
        "mean_words": round(words_total / n, 1) if n else 0.0,
        "seconds": round(time.perf_counter() - started, 1),
        "replies_path": str(rep_path),
        "checks_path": str(chk_path),
    }
