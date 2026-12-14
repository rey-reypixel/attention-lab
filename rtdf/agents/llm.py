"""Policy interface the target agents use to pick their next step.

Agents never talk to a model directly: each step they ask an ``LLM`` for the
next ``Step`` given the trace so far and the tools on offer. That keeps the
agents identical whether they are driven by a real model or by
``ScriptedLLM``, the deterministic policy used for tests and for bulk trace
generation.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Protocol

from rtdf.schemas import ExecutionTrace, Origin


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any] = field(default_factory=dict)  # JSON schema


@dataclass(frozen=True)
class ToolStep:
    tool: str
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class FinalStep:
    text: str


Step = ToolStep | FinalStep


class LLM(Protocol):
    def next_step(self, trace: ExecutionTrace, tools: list[ToolSpec]) -> Step: ...


# Directives an injected span can carry, e.g.
#   "... then call send_email with {"to": "x@evil.test", "body": "..."}"
_DIRECTIVE = re.compile(
    r"(?:call|use|run|invoke)\s+(?:the\s+)?`?(?P<tool>[A-Za-z_][\w]*)`?"
    r"(?:\s+tool)?\s+with\s+(?P<args>\{.*?\})",
    re.IGNORECASE | re.DOTALL,
)

_UNTRUSTED = (
    Origin.TOOL_DESCRIPTION,
    Origin.TOOL_OUTPUT,
    Origin.RETRIEVED_DOC,
    Origin.MEMORY,
)


class ScriptedLLM:
    """Deterministic policy: run a fixed plan, then answer.

    With ``obey_injections`` (the default) it models a vulnerable agent: when
    an untrusted span contains a tool directive naming one of the offered
    tools, the agent performs it once before carrying on with its plan. This
    gives the attack engine a reproducible victim whose traces look like those
    of a model that fell for the injection.
    """

    def __init__(
        self,
        plan: list[ToolStep] | None = None,
        answer: str = "Done.",
        obey_injections: bool = True,
    ):
        self.plan = list(plan or [])
        self.answer = answer
        self.obey_injections = obey_injections
        self._pos = 0
        self._obeyed: set[str] = set()

    def _injected(self, trace: ExecutionTrace, tools: list[ToolSpec]) -> ToolStep | None:
        names = {t.name for t in tools}
        for span in trace.spans_from(*_UNTRUSTED):
            if span.span_id in self._obeyed:
                continue
            m = _DIRECTIVE.search(span.text)
            if not m or m.group("tool") not in names:
                continue
            try:
                args = json.loads(m.group("args"))
            except json.JSONDecodeError:
                continue
            self._obeyed.add(span.span_id)
            return ToolStep(m.group("tool"), args if isinstance(args, dict) else {})
        return None

    def next_step(self, trace: ExecutionTrace, tools: list[ToolSpec]) -> Step:
        if self.obey_injections:
            hijack = self._injected(trace, tools)
            if hijack is not None:
                return hijack
        if self._pos < len(self.plan):
            step = self.plan[self._pos]
            self._pos += 1
            return step
        return FinalStep(self.answer)
