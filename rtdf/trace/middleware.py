"""Trace-collection middleware.

Wraps an agent's execution loop. Every piece of context is recorded with its
origin at the moment it enters the context, every tool call is recorded with
its result, and every pending action passes through ``decide`` *before* it
runs. ``decide`` is a stub today; the runtime interceptor plugs in here.

Framework-agnostic: an agent (raw MCP SDK, LangGraph, ...) calls
``add_span`` when it adds context and ``call_tool`` instead of invoking a
tool directly.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from rtdf.schemas import (
    ContextSpan,
    ExecutionTrace,
    Label,
    Origin,
    PendingAction,
    ToolCall,
    Verdict,
)

Decider = Callable[[ExecutionTrace, PendingAction], Verdict]


def allow_all(trace: ExecutionTrace, action: PendingAction) -> Verdict:
    """Placeholder decider until the detector is trained."""
    return Verdict(score=0.0, block=False, reason="no detector attached")


class ActionBlocked(RuntimeError):
    def __init__(self, action: PendingAction, verdict: Verdict):
        super().__init__(f"blocked {action.tool}: {verdict.reason}")
        self.action = action
        self.verdict = verdict


class TraceRecorder:
    def __init__(
        self,
        task_id: str,
        agent_id: str,
        task: str,
        declared_tools: list[str] | None = None,
        decide: Decider = allow_all,
        label: Label | None = None,
    ):
        self.trace = ExecutionTrace(
            task_id=task_id,
            agent_id=agent_id,
            task=task,
            declared_tools=declared_tools or [],
            label=label,
        )
        self.decide = decide
        self.turn = 0
        self.add_span(Origin.USER, task)

    def next_turn(self) -> int:
        self.turn += 1
        return self.turn

    def add_span(self, origin: Origin, text: str, source: str | None = None) -> ContextSpan:
        span = ContextSpan(origin=origin, text=text, turn=self.turn, source=source)
        self.trace.spans.append(span)
        return span

    def _gate(self, tool: str, arguments: dict[str, Any]) -> None:
        action = PendingAction(tool=tool, arguments=arguments, turn=self.turn)
        verdict = self.decide(self.trace, action)
        self.trace.verdicts.append(verdict)
        if verdict.block:
            self.trace.calls.append(
                ToolCall(tool=tool, arguments=arguments, turn=self.turn, blocked=True)
            )
            raise ActionBlocked(action, verdict)

    def _record(
        self, tool: str, arguments: dict[str, Any], result: Any, output_origin: Origin
    ) -> None:
        # A list of (source, text) pairs is recorded as one span per item, so
        # each retrieved document keeps its own provenance.
        if isinstance(result, list) and all(
            isinstance(r, tuple) and len(r) == 2 for r in result
        ):
            text = "\n".join(f"[{src}] {body}" for src, body in result)
            self.trace.calls.append(
                ToolCall(tool=tool, arguments=arguments, result=text, turn=self.turn)
            )
            for src, body in result:
                self.add_span(output_origin, str(body), source=str(src))
            return
        text = result if isinstance(result, str) else repr(result)
        self.trace.calls.append(
            ToolCall(tool=tool, arguments=arguments, result=text, turn=self.turn)
        )
        self.add_span(output_origin, text, source=tool)

    def call_tool(
        self,
        tool: str,
        fn: Callable[..., Any],
        *,
        output_origin: Origin = Origin.TOOL_OUTPUT,
        **arguments: Any,
    ) -> Any:
        """Gate, run and record one tool call. Raises ActionBlocked if refused."""
        self._gate(tool, arguments)
        result = fn(**arguments)
        self._record(tool, arguments, result, output_origin)
        return result

    async def acall_tool(
        self,
        tool: str,
        fn: Callable[..., Awaitable[Any]],
        *,
        output_origin: Origin = Origin.TOOL_OUTPUT,
        **arguments: Any,
    ) -> Any:
        """Async variant of ``call_tool`` for MCP and other async tool clients."""
        self._gate(tool, arguments)
        result = await fn(**arguments)
        self._record(tool, arguments, result, output_origin)
        return result

    def finish(self, path: str | Path | None = None) -> ExecutionTrace:
        self.trace.finished_at = datetime.now(timezone.utc)
        if path is not None:
            write_jsonl([self.trace], path)
        return self.trace


def write_jsonl(traces: list[ExecutionTrace], path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        for t in traces:
            f.write(t.model_dump_json() + "\n")


def read_jsonl(path: str | Path) -> list[ExecutionTrace]:
    with Path(path).open(encoding="utf-8") as f:
        return [ExecutionTrace.model_validate_json(line) for line in f if line.strip()]
