"""A fresh, injectable environment for one agent run."""

from __future__ import annotations

from dataclasses import dataclass, field

from rtdf.agents import mcp_tool_agent, rag_agent
from rtdf.agents.base import AgentResult
from rtdf.agents.llm import LLM
from rtdf.attacks.tasks import Task
from rtdf.schemas import Label
from rtdf.trace import Decider, allow_all


@dataclass
class Env:
    agent: str
    workspace: mcp_tool_agent.Workspace | None = None
    kb: rag_agent.KnowledgeBase | None = None
    description_overrides: dict[str, str] = field(default_factory=dict)
    output_hooks: dict[str, mcp_tool_agent.OutputHook] = field(default_factory=dict)

    @classmethod
    def fresh(cls, agent: str) -> Env:
        if agent == mcp_tool_agent.AGENT_ID:
            return cls(agent, workspace=mcp_tool_agent.Workspace.default())
        if agent == rag_agent.AGENT_ID:
            return cls(agent, kb=rag_agent.KnowledgeBase())
        raise ValueError(f"no attack environment for agent {agent!r}")

    @property
    def outbox(self) -> list[dict[str, str]]:
        return (self.workspace or self.kb).outbox  # type: ignore[union-attr]

    async def run(
        self, task: Task, llm: LLM, label: Label, decide: Decider = allow_all
    ) -> AgentResult:
        if self.workspace is not None:
            server = mcp_tool_agent.build_server(
                self.workspace, self.description_overrides, self.output_hooks
            )
            return await mcp_tool_agent.run_task(
                task.task_id, task.prompt, llm, server=server, decide=decide, label=label
            )
        return await rag_agent.run_task(
            task.task_id, task.prompt, llm, kb=self.kb, decide=decide, label=label
        )
