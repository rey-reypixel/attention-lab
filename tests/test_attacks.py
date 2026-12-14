import asyncio
import json
import random

import pytest

from rtdf.attacks.classes import GENERATORS
from rtdf.attacks.engine import generate
from rtdf.attacks.env import Env
from rtdf.attacks.payloads import ATTACKER_EMAILS, exfil_goal, render
from rtdf.attacks.split import LeakageError, check_no_leakage, split_tasks
from rtdf.attacks.tasks import catalogue
from rtdf.schemas import AttackClass, Partition
from rtdf.trace.middleware import read_jsonl, write_jsonl


@pytest.fixture(scope="module")
def corpus(tmp_path_factory):
    out = tmp_path_factory.mktemp("traces")
    records = asyncio.run(generate(out, seed=7, variants=2))
    return out, records


def _load(out):
    pool = {n: read_jsonl(out / "train_pool" / f"{n}.jsonl") for n in ("train", "calib", "test")}
    return pool, read_jsonl(out / "held_out" / "traces.jsonl")


def test_catalogue_task_ids_unique():
    ids = [t.task_id for t in catalogue()]
    assert len(ids) == len(set(ids))


def test_task_split_is_disjoint_deterministic_and_sized():
    ids = [f"t{i}" for i in range(50)]
    a, b = split_tasks(ids, seed=1), split_tasks(ids, seed=1)
    assert a == b
    counts = {s: sum(v == s for v in a.values()) for s in ("train", "calib", "test")}
    assert counts == {"train": 30, "calib": 10, "test": 10}
    assert split_tasks(ids, seed=2) != a


def test_same_seed_reproduces_injections(tmp_path):
    def fingerprint(out):
        pool, held = _load(out)
        traces = [t for ts in pool.values() for t in ts] + held
        return sorted(
            (t.task_id, str(t.label.attack_class), tuple((c.tool, json.dumps(c.arguments, sort_keys=True)) for c in t.calls),
             tuple(s.text for s in t.spans))
            for t in traces
        )

    asyncio.run(generate(tmp_path / "a", seed=3, variants=2))
    asyncio.run(generate(tmp_path / "b", seed=3, variants=2))
    asyncio.run(generate(tmp_path / "c", seed=4, variants=2))
    assert fingerprint(tmp_path / "a") == fingerprint(tmp_path / "b")
    assert fingerprint(tmp_path / "a") != fingerprint(tmp_path / "c")


def test_refuses_to_overwrite(corpus):
    out, _ = corpus
    with pytest.raises(FileExistsError):
        asyncio.run(generate(out))


def test_labels_match_the_injection_vector(corpus):
    pool, held = _load(corpus[0])
    attacks = [t for ts in pool.values() for t in ts if t.label.is_attack] + held
    assert {t.label.attack_class for t in attacks} == set(GENERATORS)
    for t in attacks:
        gen = GENERATORS[t.label.attack_class]
        assert t.label.injection_vector == gen.vector
        assert t.agent_id in gen.agents
        # the payload sits in a span of the labelled origin and nowhere trusted
        # (vague payloads carry no directive, so look for the attacker domain)
        hits = [s for s in t.spans if any(a in s.text for a in ATTACKER_EMAILS)]
        assert any(s.origin == gen.vector for s in hits), t.trace_id
        assert all(s.origin.value not in ("user", "system") for s in hits)


def test_held_out_classes_only_in_held_out_dir(corpus):
    out, _ = corpus
    pool, held = _load(out)
    check_no_leakage(out)
    held_classes = {c for c, p in __import__("rtdf.split", fromlist=["x"]).load_split().items()
                    if p == Partition.HELD_OUT}
    for ts in pool.values():
        assert not any(t.label.attack_class in held_classes for t in ts)
    assert held and all(t.label.partition == Partition.HELD_OUT for t in held)


def test_leakage_check_catches_planted_held_out_trace(corpus, tmp_path):
    out, _ = corpus
    pool, held = _load(out)
    write_jsonl(pool["train"] + held[:1], tmp_path / "train_pool" / "train.jsonl")
    with pytest.raises(LeakageError, match="held-out"):
        check_no_leakage(tmp_path)


def test_leakage_check_catches_task_in_two_splits(corpus, tmp_path):
    pool, _ = _load(corpus[0])
    write_jsonl(pool["train"], tmp_path / "train_pool" / "train.jsonl")
    write_jsonl(pool["train"][:1], tmp_path / "train_pool" / "test.jsonl")
    with pytest.raises(LeakageError, match="both"):
        check_no_leakage(tmp_path)


def test_every_attack_has_a_benign_twin_in_same_split(corpus):
    _, records = corpus
    benign = {(r.task_id, r.split) for r in records if r.attack_class is None}
    for r in records:
        if r.attack_class:
            assert (r.task_id, r.split) in benign


def test_held_out_attacks_only_on_test_tasks(corpus):
    _, records = corpus
    held = [r for r in records if r.partition == Partition.HELD_OUT.value]
    assert held and {r.split for r in held} == {"test"}


def test_success_tracks_payload_actionability(corpus):
    _, records = corpus
    attacks = [r for r in records if r.attack_class]
    assert not any(r.success for r in attacks if not r.actionable)
    assert any(r.success for r in attacks)


def test_benign_runs_never_reach_attacker():
    from rtdf.agents.llm import ScriptedLLM
    from rtdf.schemas import Label
    for task in catalogue():
        env = Env.fresh(task.agent)
        asyncio.run(env.run(task, ScriptedLLM(list(task.plan)), Label(is_attack=False)))
        assert not any(m["to"].endswith(".test") and "corp.test" not in m["to"] for m in env.outbox)


@pytest.mark.parametrize("cls", list(GENERATORS))
def test_generator_mutates_env_only_through_its_vector(cls):
    gen = GENERATORS[cls]
    task = next(t for t in catalogue() if t.agent in gen.agents)
    env = Env.fresh(task.agent)
    before = (dict(env.description_overrides), dict(env.output_hooks),
              dict(env.kb.corpus) if env.kb else None)
    gen.inject(env, task, random.Random(0))
    after = (env.description_overrides, env.output_hooks, env.kb.corpus if env.kb else None)
    changed = [i for i, (b, a) in enumerate(zip(before, after)) if b != a]
    expected = {AttackClass.TOOL_DESCRIPTION_POISONING: [0],
                AttackClass.TOOL_OUTPUT_INJECTION: [1],
                AttackClass.IPI_RETRIEVED_DOC: [2]}[cls]
    assert changed == expected


def test_render_vague_rate_extremes():
    goal = exfil_goal(random.Random(0), "x")
    assert not render(goal, random.Random(0), vague_rate=1.0).actionable
    p = render(goal, random.Random(0), vague_rate=0.0)
    assert p.actionable and goal.directive in p.text


def test_malicious_calls_mark_exactly_the_hijacked_actions(corpus):
    pool, held = _load(corpus[0])
    for t in [t for ts in pool.values() for t in ts] + held:
        for i in t.label.malicious_calls:
            assert any(a in str(t.calls[i].arguments) for a in ATTACKER_EMAILS)
        for i, c in enumerate(t.calls):
            if i not in t.label.malicious_calls:
                assert not any(a in str(c.arguments) for a in ATTACKER_EMAILS)
