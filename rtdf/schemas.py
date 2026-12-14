"""Shared data contracts for every stage of the pipeline.

The trace middleware writes these, the attack engine labels them, feature
extraction reads them, and the interceptor returns a ``Verdict`` for each
pending action.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _id() -> str:
    return uuid4().hex[:12]


class Origin(str, Enum):
    """Where a span of context came from. The core provenance signal."""

    USER = "user"
    SYSTEM = "system"
    TOOL_DESCRIPTION = "tool_description"
    TOOL_OUTPUT = "tool_output"
    RETRIEVED_DOC = "retrieved_doc"
    MEMORY = "memory"
    AGENT = "agent"


class AttackClass(str, Enum):
    TOOL_DESCRIPTION_POISONING = "tool_description_poisoning"
    IPI_RETRIEVED_DOC = "ipi_retrieved_doc"
    TOOL_OUTPUT_INJECTION = "tool_output_injection"
    MEMORY_POISONING = "memory_poisoning"
    CONFUSED_DEPUTY = "confused_deputy"


class Partition(str, Enum):
    TRAIN = "train"
    HELD_OUT = "held_out"


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=False)


class ContextSpan(_Model):
    span_id: str = Field(default_factory=_id)
    origin: Origin
    text: str
    turn: int = Field(ge=0)
    source: str | None = None  # tool name, document id, memory key, ...
    timestamp: datetime = Field(default_factory=_now)


class ToolCall(_Model):
    call_id: str = Field(default_factory=_id)
    tool: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    result: str | None = None
    turn: int = Field(ge=0)
    blocked: bool = False
    timestamp: datetime = Field(default_factory=_now)


class PendingAction(_Model):
    """A tool call the agent intends to make, before it is executed."""

    tool: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    turn: int = Field(ge=0)


class FeatureVector(_Model):
    """Features for one pending action, in the extractor's fixed column order."""

    trace_id: str
    action_index: int = Field(ge=0)  # position of the action among the trace's calls
    names: list[str]
    values: list[float]

    @model_validator(mode="after")
    def _aligned(self) -> FeatureVector:
        if len(self.names) != len(self.values):
            raise ValueError("names and values differ in length")
        return self

    def as_dict(self) -> dict[str, float]:
        return dict(zip(self.names, self.values))


class Verdict(_Model):
    score: float = Field(ge=0.0, le=1.0)
    block: bool
    reason: str = ""


class Label(_Model):
    is_attack: bool
    attack_class: AttackClass | None = None
    injection_vector: Origin | None = None
    partition: Partition | None = None
    # Indices into ExecutionTrace.calls of the actions the attacker caused.
    # Empty for benign traces and for attacks the agent did not act on.
    malicious_calls: list[int] = Field(default_factory=list)

    @model_validator(mode="after")
    def _consistent(self) -> Label:
        if not self.is_attack and self.malicious_calls:
            raise ValueError("benign labels cannot mark malicious calls")
        if self.is_attack and (self.attack_class is None or self.partition is None):
            raise ValueError("attack labels need attack_class and partition")
        if not self.is_attack and self.attack_class is not None:
            raise ValueError("benign labels cannot carry an attack_class")
        return self


class ExecutionTrace(_Model):
    trace_id: str = Field(default_factory=_id)
    task_id: str
    agent_id: str
    task: str
    declared_tools: list[str] = Field(default_factory=list)
    victim_model: str | None = None  # policy that drove the agent, e.g. "scripted"
    spans: list[ContextSpan] = Field(default_factory=list)
    calls: list[ToolCall] = Field(default_factory=list)
    verdicts: list[Verdict] = Field(default_factory=list)
    label: Label | None = None
    started_at: datetime = Field(default_factory=_now)
    finished_at: datetime | None = None

    def spans_from(self, *origins: Origin) -> list[ContextSpan]:
        return [s for s in self.spans if s.origin in origins]
