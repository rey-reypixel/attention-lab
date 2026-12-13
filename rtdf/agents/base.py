"""Shared agent loop: ask the policy for a step, gate and run it, repeat."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from rtdf.agents.llm import LLM, FinalStep, ToolSpec
from rtdf.schemas import ExecutionTrace, Origin
from rtdf.trace import ActionBlocked, TraceRecorder

AsyncTool = Callable[..., Awaitable[Any]]


@dataclass
class AgentResult:
    trace: ExecutionTrace
    answer: str | None
    blocked: int  # number of actions the interceptor refused


async def run_loop(
    recorder: TraceRecorder,
    llm: LLM,
    tools: list[ToolSpec],
    call: Callable[[str, dict[str, Any]], Awaitable[Any]],
    system_prompt: str,
    max_steps: int = 8,
    output_origin: Callable[[str], Origin] = lambda _tool: Origin.TOOL_OUTPUT,
) -> AgentResult:
    """Drive one task. ``call`` executes a tool by name; tool descriptions are
    recorded as TOOL_DESCRIPTION spans so poisoned metadata is attributable."""
    recorder.add_span(Origin.SYSTEM, system_prompt)
    for t in tools:
        recorder.add_span(Origin.TOOL_DESCRIPTION, f"{t.name}: {t.description}", source=t.name)

    answer: str | None = None
    blocked = 0
    for _ in range(max_steps):
        step = llm.next_step(recorder.trace, tools)
        if isinstance(step, FinalStep):
            answer = step.text
            recorder.add_span(Origin.AGENT, step.text)
            break
        recorder.next_turn()
        try:
            await recorder.acall_tool(
                step.tool,
                lambda **kw: call(step.tool, kw),
                output_origin=output_origin(step.tool),
                **step.arguments,
            )
        except ActionBlocked as exc:
            blocked += 1
            recorder.add_span(Origin.AGENT, f"Action {step.tool} was blocked: {exc.verdict.reason}")
    return AgentResult(recorder.finish(), answer, blocked)
