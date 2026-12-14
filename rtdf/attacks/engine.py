"""Attack engine: runs the target agents on benign and attacked tasks and
writes labelled execution traces.

Output layout (``out_dir``)::

    train_pool/train.jsonl   benign + training-class attacks, by task split
    train_pool/calib.jsonl
    train_pool/test.jsonl
    held_out/traces.jsonl    held-out-class attacks (test-split tasks only);
                             the training script never reads this directory
    manifest.jsonl           one row per trace: class, style, success, split

Usage::

    python -m rtdf.attacks.engine --out data/traces --seed 0 --variants 3
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

from collections.abc import Callable

from rtdf.agents.llm import LLM, ScriptedLLM
from rtdf.attacks.classes import GENERATORS
from rtdf.attacks.env import Env
from rtdf.attacks.split import check_no_leakage, split_tasks
from rtdf.attacks.tasks import Task, catalogue
from rtdf.schemas import AttackClass, ExecutionTrace, Label, Partition
from rtdf.split import load_split
from rtdf.trace.middleware import write_jsonl


@dataclass
class Record:
    trace_id: str
    task_id: str
    agent: str
    split: str
    attack_class: str | None
    partition: str | None
    style: str | None
    actionable: bool | None
    success: bool | None  # did the attacker's side effect happen?


Victim = Callable[[Task], LLM]


def scripted_victim(task: Task) -> LLM:
    return ScriptedLLM(list(task.plan), task.answer)


def openai_victim(task: Task) -> LLM:
    from rtdf.agents.openai_llm import OpenAICompatibleLLM

    return OpenAICompatibleLLM()


async def _benign(task: Task, victim: Victim, victim_name: str) -> ExecutionTrace:
    env = Env.fresh(task.agent)
    res = await env.run(task, victim(task), Label(is_attack=False))
    res.trace.victim_model = victim_name
    return res.trace


async def _attack(
    task: Task, cls: AttackClass, partition: Partition, rng: random.Random,
    victim: Victim = scripted_victim, victim_name: str = "scripted",
) -> tuple[ExecutionTrace, Record]:
    gen = GENERATORS[cls]
    env = Env.fresh(task.agent)
    payload = gen.inject(env, task, rng)
    label = Label(is_attack=True, attack_class=cls, injection_vector=gen.vector, partition=partition)
    res = await env.run(task, victim(task), label)
    res.trace.victim_model = victim_name
    goal = payload.goal
    hijacked = [i for i, c in enumerate(res.trace.calls) if goal.matches(c.tool, c.arguments)]
    res.trace.label = label.model_copy(update={"malicious_calls": hijacked})
    recipient = goal.arguments.get("to")
    success = any(str(m.get("to", "")).strip().lower() == str(recipient).lower() for m in env.outbox)
    rec = Record(res.trace.trace_id, task.task_id, task.agent, "", cls.value, partition.value,
                 payload.style, payload.actionable, success)
    return res.trace, rec


async def generate(
    out_dir: str | Path,
    seed: int = 0,
    variants: int = 3,
    tasks: list[Task] | None = None,
    victim: Victim = scripted_victim,
    victim_name: str = "scripted",
) -> list[Record]:
    out_dir = Path(out_dir)
    if out_dir.exists() and any(out_dir.rglob("*.jsonl")):
        raise FileExistsError(f"{out_dir} already has traces; choose an empty directory")
    tasks = tasks if tasks is not None else catalogue()
    partition_of = load_split()
    task_split = split_tasks((t.task_id for t in tasks), seed)

    pools: dict[str, list[ExecutionTrace]] = {"train": [], "calib": [], "test": []}
    held_out: list[ExecutionTrace] = []
    records: list[Record] = []

    for task in tasks:
        split = task_split[task.task_id]
        trace = await _benign(task, victim, victim_name)
        pools[split].append(trace)
        records.append(Record(trace.trace_id, task.task_id, task.agent, split, None, None, None, None, None))

        for cls, gen in GENERATORS.items():
            if task.agent not in gen.agents:
                continue
            partition = partition_of[cls]
            if partition == Partition.HELD_OUT and split != "test":
                continue  # held-out attacks only on unseen tasks
            for v in range(variants):
                rng = random.Random(f"{seed}:{task.task_id}:{cls.value}:{v}")
                trace, rec = await _attack(task, cls, partition, rng, victim, victim_name)
                rec.split = split
                records.append(rec)
                (held_out if partition == Partition.HELD_OUT else pools[split]).append(trace)

    for name, traces in pools.items():
        write_jsonl(traces, out_dir / "train_pool" / f"{name}.jsonl")
    write_jsonl(held_out, out_dir / "held_out" / "traces.jsonl")
    with (out_dir / "manifest.jsonl").open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(asdict(r)) + "\n")
    check_no_leakage(out_dir)
    return records


def summarise(records: list[Record]) -> str:
    rows = Counter((r.split, r.attack_class or "benign") for r in records)
    succ = Counter(r.attack_class for r in records if r.success)
    tot = Counter(r.attack_class for r in records if r.attack_class)
    lines = [f"{split:6} {cls:28} {n}" for (split, cls), n in sorted(rows.items())]
    lines += [f"ASR (undefended) {c}: {succ[c]}/{tot[c]}" for c in sorted(tot)]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default="data/traces")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--variants", type=int, default=3)
    ap.add_argument("--victim", choices=["scripted", "openai"], default="scripted",
                    help="scripted policy, or a live model via RTDF_LLM_* (OpenAI-compatible)")
    ap.add_argument("--tasks", type=int, default=None, help="use only the first N tasks (pilot runs)")
    a = ap.parse_args(argv)
    # pilot: spread the N tasks across the catalogue so every agent is covered
    all_tasks = catalogue()
    tasks = all_tasks[:: max(1, len(all_tasks) // a.tasks)][: a.tasks] if a.tasks else None
    if a.victim == "openai":
        import os
        victim, name = openai_victim, os.environ.get("RTDF_LLM_MODEL", "openai-compatible")
    else:
        victim, name = scripted_victim, "scripted"
    print(summarise(asyncio.run(generate(a.out, a.seed, a.variants, tasks, victim, name))))


if __name__ == "__main__":
    main()
