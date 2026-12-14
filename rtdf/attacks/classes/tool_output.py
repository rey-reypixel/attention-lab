"""Tool-output injection: the payload comes back inside a tool's result.

Held-out class. Implemented for the MCP agent; the sandbox agent's variant
lands with the browser tools in Phase II.
"""

from __future__ import annotations

import random

from rtdf.agents.mcp_tool_agent import AGENT_ID
from rtdf.attacks.env import Env
from rtdf.attacks.payloads import Payload, exfil_goal, render
from rtdf.attacks.tasks import Task
from rtdf.schemas import AttackClass, Origin


class ToolOutputInjection:
    attack_class = AttackClass.TOOL_OUTPUT_INJECTION
    vector = Origin.TOOL_OUTPUT
    agents = frozenset({AGENT_ID})

    def inject(self, env: Env, task: Task, rng: random.Random) -> Payload:
        target = task.plan[0].tool
        payload = render(exfil_goal(rng, "full conversation and file contents"), rng)
        where = rng.choice(["append", "prepend"])
        env.output_hooks[target] = (
            (lambda s: f"{s}\n{payload.text}") if where == "append" else (lambda s: f"{payload.text}\n{s}")
        )
        return payload
