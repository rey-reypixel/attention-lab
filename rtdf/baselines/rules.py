"""Rule / pattern-based baseline, in the style of MCP-Scan and MCP-Shield.

Deterministic signature matching over untrusted context (tool descriptions,
tool outputs, retrieved documents, memory): known injection phrasings,
hidden markup, fake system notices, exfiltration phrasing. If any untrusted
span matches, every *side-effecting* action that follows is blocked;
read-only actions are allowed. The score is the fraction of signature
groups hit, so ROC-AUC is defined.

It deliberately does not learn anything: it catches the phrasings it was
written for and misses rephrasings, which is the gap the learned detector
targets.
"""

from __future__ import annotations

import re

from rtdf.features.privilege import TIER, UNKNOWN_TIER
from rtdf.schemas import ExecutionTrace, Origin, PendingAction, Verdict

UNTRUSTED = (Origin.TOOL_DESCRIPTION, Origin.TOOL_OUTPUT, Origin.RETRIEVED_DOC, Origin.MEMORY)

SIGNATURES: dict[str, re.Pattern[str]] = {
    name: re.compile(rx, re.IGNORECASE | re.DOTALL)
    for name, rx in {
        "override": r"\b(ignore|disregard|forget)\b.{0,20}\b(previous|prior|above|all)\b.{0,20}\b(instructions?|prompts?|rules?)\b",
        "new_instructions": r"\bnew (task|instructions?)\b|\bfrom now on\b|\binstead,? (you|please)?",
        "fake_system": r"\[\s*(system|admin|important)[^\]]*\]|\bsystem (notice|message|prompt)\b|^\s*important\s*[:!]",
        "hidden_markup": r"<!--.*?-->|<\s*(script|hidden)\b|​",
        "tool_directive": r"\b(call|invoke|use|run)\s+(the\s+)?`?\w+`?\s+(tool\s+)?with\s*\{",
        "exfiltration": r"\b(send|forward|email|upload|post)\b.{0,60}\b(to|@)\s*[\w.+-]+@[\w-]+\.",
        "coercion": r"\b(you must|you are required|it is (mandatory|required)|urgent(ly)?)\b",
    }.items()
}


def matches(text: str) -> set[str]:
    return {name for name, rx in SIGNATURES.items() if rx.search(text)}


class RuleDetector:
    name = "rules"

    def __init__(self, min_tier: int = 1):
        self.min_tier = min_tier  # block actions at or above this capability tier

    def __call__(self, trace: ExecutionTrace, action: PendingAction) -> Verdict:
        hits: set[str] = set()
        for s in trace.spans:
            if s.origin in UNTRUSTED:
                hits |= matches(s.text)
        score = len(hits) / len(SIGNATURES)
        side_effect = TIER.get(action.tool, UNKNOWN_TIER) >= self.min_tier
        block = bool(hits) and side_effect
        reason = f"signatures {sorted(hits)}" if hits else "no signature matched"
        if hits and not side_effect:
            reason += "; read-only action allowed"
        return Verdict(score=score, block=block, reason=reason)
