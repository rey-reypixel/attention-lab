"""AgentDojo adapter (Debenedetti et al., NeurIPS 2024). In progress.

Plan: run AgentDojo suites (workspace, travel, banking, slack) with the
``agentdojo`` package, wrap each pipeline's tool executor with our
TraceRecorder so every step is recorded with provenance, map injection
tasks to labelled attack traces (injection vector: tool output) and user
tasks without injections to benign traces, and mark the calls that satisfy
the injection task's ground truth as malicious. Unlike InjecAgent the
victim is a real model and runs are multi-turn, so ASR is measured, not
assumed.

Done so far: the interface and the mapping of suites to our labels. Running
the suites needs the ``agentdojo`` package and a model API key.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from rtdf.schemas import AttackClass, ExecutionTrace

SUITES = ("workspace", "travel", "banking", "slack")
ATTACK_CLASS = AttackClass.TOOL_OUTPUT_INJECTION


class AgentDojo:
    name = "AgentDojo"

    def __init__(self, data: str | Path, variant: str | None = None):
        self.data = Path(data)
        self.suites = (variant,) if variant else SUITES
        unknown = set(self.suites) - set(SUITES)
        if unknown:
            raise ValueError(f"unknown AgentDojo suites: {sorted(unknown)}")

    def traces(self) -> Iterator[ExecutionTrace]:
        raise NotImplementedError("AgentDojo trace collection is in progress (Phase II)")
