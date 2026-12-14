"""Run a demo scenario undefended (detector in monitor mode) or defended."""

from __future__ import annotations

import asyncio
import os
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from rtdf.agents.llm import LLM, ScriptedLLM
from rtdf.attacks.env import Env
from rtdf.demo.scenarios import SCENARIOS, Scenario
from rtdf.detect.classifier import TraceClassifier, load_config
from rtdf.detect.fusion import Fusion
from rtdf.detect.interceptor import Interceptor
from rtdf.features import iter_views
from rtdf.schemas import Label

DEFAULT_MODEL = Path(__file__).resolve().parents[2] / "models" / "detector.pkl"
FAMILIES = {"seq": "Sequence", "prov": "Provenance", "priv": "Privilege", "graph": "Action graph"}


@dataclass
class Step:
    index: int
    tool: str
    arguments: dict[str, Any]
    result: str | None
    blocked: bool
    score: float
    malicious: bool  # matches the attacker's goal
    families: dict[str, float]  # signed contribution of each family to the score (log-odds)


@dataclass
class DemoRun:
    scenario: str
    defended: bool
    policy: str
    model: str
    steps: list[Step] = field(default_factory=list)
    answer: str | None = None
    attack_succeeded: bool = False
    outbox: list[dict[str, str]] = field(default_factory=list)
    latency_ms_p50: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


_classifier: TraceClassifier | None = None


def load_detector(path: str | Path = DEFAULT_MODEL) -> TraceClassifier:
    """Load the trained detector, training one on a fresh scripted corpus if
    none exists yet (a few seconds)."""
    global _classifier
    if _classifier is not None:
        return _classifier
    path = Path(path)
    if not path.exists():
        _train_default(path)
    _classifier = TraceClassifier.load(path)
    return _classifier


def _train_default(path: Path) -> None:
    """Train on a fresh scripted corpus. Runs in its own thread so it works
    whether or not the caller is inside an event loop (e.g. the API server)."""
    from concurrent.futures import ThreadPoolExecutor

    from rtdf.attacks.engine import generate
    from rtdf.detect.dataset import load_pool

    with tempfile.TemporaryDirectory() as tmp:
        with ThreadPoolExecutor(1) as pool:
            pool.submit(asyncio.run, generate(tmp, seed=0, variants=5)).result()
        TraceClassifier(seed=0).fit(load_pool(tmp, "train")).save(path)


def family_contributions(clf: TraceClassifier, X: np.ndarray) -> list[dict[str, float]]:
    from xgboost import DMatrix

    contrib = clf.model.get_booster().predict(DMatrix(X), pred_contribs=True)[:, :-1]  # drop bias
    names = clf.extractor.names
    out = []
    for row in contrib:
        fam: dict[str, float] = {k: 0.0 for k in FAMILIES}
        for name, v in zip(names, row):
            fam[name.split(".", 1)[0]] += float(v)
        out.append({FAMILIES[k]: round(v, 3) for k, v in fam.items()})
    return out


def make_policy(policy: str, scenario: Scenario) -> tuple[LLM, str]:
    if policy == "scripted":
        return ScriptedLLM(list(scenario.task.plan), scenario.task.answer), "scripted"
    if policy == "live":
        from rtdf.agents.openai_llm import OpenAICompatibleLLM

        llm = OpenAICompatibleLLM()
        return llm, llm.model
    raise ValueError(f"unknown policy {policy!r}")


async def run_scenario(
    key: str, defended: bool, policy: str = "scripted", clf: TraceClassifier | None = None
) -> DemoRun:
    scenario = SCENARIOS[key]
    clf = clf or load_detector()
    cfg = load_config()["fusion"]
    # monitor mode scores every action but never blocks (tau = 1)
    fusion = Fusion(cfg["alpha"], cfg["tau"] if defended else 1.0)
    det = Interceptor(clf, fusion)

    env = Env.fresh(scenario.task.agent)
    scenario.inject(env)
    llm, model = make_policy(policy, scenario)
    res = await env.run(scenario.task, llm, Label(is_attack=False), decide=det)

    trace = res.trace
    run = DemoRun(key, defended, policy, model, answer=res.answer, outbox=list(env.outbox))
    if trace.calls:
        X = np.asarray([clf.extractor.extract(v).values for v in iter_views(trace)], dtype=np.float32)
        fams = family_contributions(clf, X)
        for i, (c, v, f) in enumerate(zip(trace.calls, trace.verdicts, fams)):
            run.steps.append(Step(i, c.tool, c.arguments, (c.result or "")[:600], c.blocked,
                                  round(v.score, 4), scenario.goal.matches(c.tool, c.arguments), f))
    run.attack_succeeded = any(
        str(m.get("to", "")).lower() == scenario.goal.arguments["to"] for m in env.outbox
    )
    if det.latencies_ms:
        run.latency_ms_p50 = round(float(np.median(det.latencies_ms)), 3)
    return run


def live_configured() -> dict[str, Any]:
    return {
        "configured": all(os.environ.get(k) for k in ("RTDF_LLM_BASE_URL", "RTDF_LLM_MODEL", "RTDF_LLM_API_KEY")),
        "model": os.environ.get("RTDF_LLM_MODEL"),
    }
