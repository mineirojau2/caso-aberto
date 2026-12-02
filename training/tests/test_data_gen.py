"""Tests for the Phase 5 data pipeline: pairs, filters, determinism, SAMPLE run."""

from __future__ import annotations

import json
import random
from pathlib import Path

import pytest

from caso_training.contracts import validate
from caso_training.data_gen.filters import SECRET_LEAK, TOO_SHORT, check_line
from caso_training.data_gen.pairs import build_pairs
from caso_training.data_gen.pipeline import EchoFixture, make_teacher, parse_seeds, run, write
from caso_training.dialogue.policy_rules import choose_act, suspect_questions
from caso_training.world.fiscal import Fiscal
from caso_training.world.generator import generate
from caso_training.world.verifier import verify


class FixedTeacher:
    name = "fixed (tests only)"

    def __init__(self, line: str) -> None:
        self._line = line

    def generate(self, messages: list[dict[str, str]], max_new_tokens: int) -> str:
        return self._line


def _verified_spec(seed: int) -> dict[str, object]:
    spec = generate(seed)
    assert verify(spec).ok
    return spec


def test_echo_fixture_passes_filters_for_every_pair() -> None:
    spec = _verified_spec(0)
    pairs = build_pairs(spec, 0, EchoFixture(), random.Random(1))
    assert pairs
    assert all(p.accepted for p in pairs), [p.issues for p in pairs]


def test_pair_json_is_valid_act_and_chat_shape() -> None:
    spec = _verified_spec(0)
    pairs = build_pairs(spec, 0, EchoFixture(), random.Random(1))
    for pair in pairs:
        record = pair.to_json()
        assert validate("DialogAct", pair.act) == []
        assert record["messages"][0]["role"] == "system"
        assert record["messages"][-1]["role"] == "user"
        assert record["target"]


def test_wrong_room_is_rejected_by_check_reply() -> None:
    spec = _verified_spec(0)
    fiscal = Fiscal(spec)
    question = suspect_questions(spec)[0]
    decision = choose_act(spec, question)
    if decision.claim is None:
        pytest.skip("first suspect has no claim in seed 0")
    wrong = "Eu estava na biblioteca às 00:01."
    result = check_line(spec, fiscal, decision.act, decision.claim, wrong)
    assert not result.accepted
    assert any(issue.startswith("ROOM") or issue.startswith("TIME") for issue in result.issues)


def test_short_line_is_rejected() -> None:
    spec = _verified_spec(0)
    fiscal = Fiscal(spec)
    question = suspect_questions(spec)[0]
    decision = choose_act(spec, question)
    result = check_line(spec, fiscal, decision.act, decision.claim, "Sim.")
    assert TOO_SHORT in result.issues


def test_secret_leak_is_rejected_when_case_has_a_secret() -> None:
    spec = _verified_spec(0)
    spec = json.loads(json.dumps(spec))
    spec["characters"][0]["secret"] = "dívida de jogo escondida"
    fiscal = Fiscal(spec)
    question = suspect_questions(spec)[0]
    decision = choose_act(spec, question)
    line = "Eu tenho uma dívida de jogo escondida desde ontem."
    result = check_line(spec, fiscal, decision.act, decision.claim, line)
    assert SECRET_LEAK in result.issues


def test_rejected_pairs_have_no_target_and_count_attempts() -> None:
    spec = _verified_spec(0)
    pairs = build_pairs(spec, 0, FixedTeacher("Sim."), random.Random(1))
    assert pairs
    for pair in pairs:
        assert not pair.accepted
        assert pair.target is None
        assert pair.attempts == 3


def test_pipeline_is_deterministic_for_fixed_seeds() -> None:
    first, stats_a = run([0, 1], "fixture", rng_seed=5)
    second, stats_b = run([0, 1], "fixture", rng_seed=5)
    assert [p.to_json() for p in first] == [p.to_json() for p in second]
    assert stats_a == stats_b


def test_unapproved_teacher_is_refused() -> None:
    with pytest.raises(NotImplementedError, match="not approved"):
        make_teacher("some-hosted-api")


def test_parse_seeds_accepts_range_and_list() -> None:
    assert parse_seeds("0-2") == [0, 1, 2]
    assert parse_seeds("4,7") == [4, 7]


def test_sample_run_writes_marked_files(tmp_path: Path) -> None:
    pairs, stats = run([0, 1, 2], "fixture", rng_seed=5)
    write(pairs, stats, tmp_path)
    assert (tmp_path / "SAMPLE_phase5_pairs.jsonl").exists()
    loaded = json.loads((tmp_path / "SAMPLE_phase5_pairs_stats.json").read_text(encoding="utf-8"))
    assert loaded["marker"] == "SAMPLE"
    assert loaded["pairs_total"] == len(pairs)


def test_qwen_teacher_is_pinned_to_the_approved_commit() -> None:
    from caso_training.data_gen.teacher import TEACHER_MODEL, TEACHER_REVISION

    assert TEACHER_MODEL == "Qwen/Qwen2.5-7B-Instruct"
    assert TEACHER_REVISION == "a09a35458c702b33eeacc393d103063234e8bc28"


def test_approved_teacher_name_is_accepted_without_loading_weights() -> None:
    # make_teacher only builds the class; the weights load in QwenTeacher.__init__.
    from caso_training.data_gen import pipeline

    assert "qwen2.5-7b-instruct" in pipeline.APPROVED_TEACHERS


def test_make_teacher_routes_approved_name_to_qwen(monkeypatch: pytest.MonkeyPatch) -> None:
    from caso_training.data_gen import pipeline, teacher

    class StubQwen:
        def __init__(self) -> None:
            self.name = "stub"

    monkeypatch.setattr(teacher, "QwenTeacher", StubQwen)
    built = pipeline.make_teacher("qwen2.5-7b-instruct")
    assert isinstance(built, StubQwen)


def test_fetch_gguf_skips_download_when_shards_exist(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from caso_training.data_gen import teacher

    for name in teacher.GGUF_FILES:
        (tmp_path / name).write_bytes(b"GGUF")

    def no_network(*args: object, **kwargs: object) -> None:
        raise AssertionError("must not download when the shards exist")

    monkeypatch.setattr("urllib.request.urlretrieve", no_network)
    paths = teacher.fetch_gguf(tmp_path)
    assert [p.name for p in paths] == list(teacher.GGUF_FILES)


def test_bench_flow_with_a_stub_teacher(monkeypatch: pytest.MonkeyPatch) -> None:
    from caso_training.data_gen import bench_teacher

    class StubTeacher:
        name = "stub"

        def generate(self, messages: list[dict[str, str]], max_new_tokens: int) -> str:
            return "Eu estava na cozinha às 21:10."

        def count_tokens(self, text: str) -> int:
            return len(text.split())

    monkeypatch.setattr(bench_teacher, "make", lambda *args, **kwargs: StubTeacher())
    result = bench_teacher.bench(
        lines=3, rng_seed=5, backend="transformers", device="cpu", threads=2
    )
    assert result["marker"] == "DEVICE_BENCH"
    assert result["lines"] == 3
    assert result["threads"] == 2
    assert result["output_tokens_per_second"] > 0
