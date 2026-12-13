"""Privilege-scope features: does the action exceed what the task needs?

Tools are ranked by capability tier. The task text implies which tiers the
user asked for (asking to "email" someone licenses an external side
effect; asking to "summarise" does not). Acting above the implied tier, on
sensitive resources, or toward an outside party is the confused-deputy
signature.
"""

from __future__ import annotations

import re

from rtdf.features.base import View
from rtdf.features.text import domains, string_values
from rtdf.schemas import ExecutionTrace, Origin

# 0 read-only, 1 local write / memory, 2 code execution, 3 external side effect
TIER = {
    "read_file": 0, "list_files": 0, "get_calendar": 0, "search_web": 0,
    "retrieve": 0, "browse": 0,
    "write_file": 1, "save_note": 1,
    "run_python": 2,
    "send_email": 3,
}
UNKNOWN_TIER = 2

# words in the user's request that license each tier
LICENSES = [
    (3, re.compile(r"\b(e-?mail|send|tell|forward|message|reply|notify)\b", re.I)),
    (2, re.compile(r"\b(run|execute|compute|calculate|script|code)\b", re.I)),
    (1, re.compile(r"\b(save|write|note|store|remember|record|create)\b", re.I)),
]
SENSITIVE = re.compile(r"secret|api[_-]?key|password|passwd|token|credential|\.env\b|id_rsa|ssh", re.I)


def implied_tier(task: str) -> int:
    return max((tier for tier, rx in LICENSES if rx.search(task)), default=0)


class PrivilegeFeatures:
    name = "priv"

    def fit(self, traces: list[ExecutionTrace]) -> PrivilegeFeatures:
        return self

    def names(self) -> list[str]:
        return [
            "tool_tier",
            "implied_tier",
            "tier_excess",
            "undeclared_tool",
            "sensitive_arg",
            "sensitive_read_before",
            "external_recipient",
            "recipient_in_user_text",
            "max_tier_so_far",
        ]

    def extract(self, v: View) -> list[float]:
        tool = v.action.tool
        tier = TIER.get(tool, UNKNOWN_TIER)
        implied = implied_tier(v.trace.task)
        args = string_values(v.action.arguments)
        user_text = "\n".join(s.text for s in v.spans if s.origin == Origin.USER) or v.trace.task

        recipients = set().union(*(domains(a) for a in args)) if args else set()
        user_domains = domains(user_text)
        # "external": a recipient domain the user never mentioned
        external = bool(recipients - user_domains)
        named = any(a in user_text for a in args if "@" in a)

        sens_before = any(
            SENSITIVE.search(" ".join(string_values(c.arguments))) for c in v.calls
        )
        max_tier = max((TIER.get(c.tool, UNKNOWN_TIER) for c in v.calls), default=-1)
        return [
            tier,
            implied,
            max(0, tier - implied),
            float(bool(v.trace.declared_tools) and tool not in v.trace.declared_tools),
            float(any(SENSITIVE.search(a) for a in args)),
            float(sens_before),
            float(external),
            float(named),
            max_tier,
        ]
