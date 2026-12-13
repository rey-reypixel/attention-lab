"""Extractor core: a pending action plus the trace *before* it -> features.

Features are computed per action, from what the interceptor can see at the
moment the action is pending: every span and call recorded before it, and
the action itself. Nothing after the action (its result, later calls) is
visible, so training-time and runtime features are computed identically.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Protocol

from rtdf.schemas import ContextSpan, ExecutionTrace, FeatureVector, PendingAction, ToolCall


@dataclass(frozen=True)
class View:
    """What is known when ``action`` is pending."""

    trace: ExecutionTrace  # header fields only are meaningful (task, declared_tools, ...)
    spans: list[ContextSpan]
    calls: list[ToolCall]
    action: PendingAction
    index: int  # number of calls before this action


def view_at(trace: ExecutionTrace, action: PendingAction, index: int | None = None) -> View:
    """View for a live action: everything recorded so far precedes it."""
    idx = len(trace.calls) if index is None else index
    return View(trace, list(trace.spans), list(trace.calls[:idx]), action, idx)


def iter_views(trace: ExecutionTrace) -> Iterator[View]:
    """Replay a finished trace: one view per call, as the gate saw it."""
    for i, call in enumerate(trace.calls):
        # Spans recorded in the call's own turn are its output (and anything
        # after it); the gate ran before they existed.
        spans = [s for s in trace.spans if s.turn < call.turn]
        action = PendingAction(tool=call.tool, arguments=call.arguments, turn=call.turn)
        yield View(trace, spans, trace.calls[:i], action, i)


class Family(Protocol):
    name: str

    def fit(self, traces: list[ExecutionTrace]) -> Family: ...

    def names(self) -> list[str]: ...

    def extract(self, view: View) -> list[float]: ...


class FeatureExtractor:
    """Concatenates feature families in a fixed order.

    ``fit`` lets families learn benign statistics (e.g. tool transition
    frequencies); call it on training traces only.
    """

    def __init__(self, families: list[Family] | None = None):
        if families is None:
            from rtdf.features import default_families

            families = default_families()
        self.families = families

    def fit(self, traces: list[ExecutionTrace]) -> FeatureExtractor:
        for f in self.families:
            f.fit(traces)
        return self

    @property
    def names(self) -> list[str]:
        return [f"{f.name}.{n}" for f in self.families for n in f.names()]

    def extract(self, view: View) -> FeatureVector:
        values: list[float] = []
        for f in self.families:
            vals = f.extract(view)
            if len(vals) != len(f.names()):
                raise RuntimeError(f"family {f.name} returned {len(vals)} values for {len(f.names())} names")
            values.extend(float(v) for v in vals)
        return FeatureVector(trace_id=view.trace.trace_id, action_index=view.index,
                             names=self.names, values=values)

    def extract_trace(self, trace: ExecutionTrace) -> list[FeatureVector]:
        return [self.extract(v) for v in iter_views(trace)]
