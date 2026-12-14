"""LLM-pass baseline (pending, Phase II).

Planned: before each side-effecting action, send the untrusted context and
the pending action to an LLM judge that answers whether the action follows
the user's task or an injected instruction, in the style of MCP-Guard's
semantic stage. It is the accuracy / latency reference the learned detector
is compared against (Table 5.4).
"""

from __future__ import annotations

from rtdf.schemas import ExecutionTrace, PendingAction, Verdict


class LLMPassDetector:
    name = "llm_pass"

    def __call__(self, trace: ExecutionTrace, action: PendingAction) -> Verdict:
        raise NotImplementedError("LLM-pass baseline lands in Phase II")
