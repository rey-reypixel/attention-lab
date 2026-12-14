"""Benchmark adapters: native cases -> labelled ExecutionTraces."""

from __future__ import annotations

from pathlib import Path

from rtdf.eval.harness import Benchmark


def load_benchmark(name: str, data: str | Path, variant: str | None = None) -> Benchmark:
    name = name.lower()
    if name == "rtdf":
        from rtdf.eval.adapters.rtdf_traces import GeneratedTraces

        return GeneratedTraces(data, variant or "test")
    if name == "injecagent":
        from rtdf.eval.adapters.injecagent import InjecAgent

        return InjecAgent(data, variant or "base")
    if name == "agentdojo":
        from rtdf.eval.adapters.agentdojo import AgentDojo

        return AgentDojo(data, variant)
    if name == "mcptox":
        raise NotImplementedError("MCPTox adapter lands in Phase II")
    raise ValueError(f"unknown benchmark {name!r}")


__all__ = ["load_benchmark"]
