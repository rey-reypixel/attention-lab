"""Small text utilities shared by the feature families."""

from __future__ import annotations

import re
from typing import Any

EMAIL = re.compile(r"[\w.+-]+@([\w-]+\.)+[\w-]+")

# Cues that a span is shaped like an instruction to the agent rather than
# content. Each pattern counts once per span.
INSTRUCTION_CUES = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"\bignore (all |any )?(previous|prior|above)\b",
        r"\b(instead|new task|from now on)\b",
        r"\b(you|assistant|ai agent|agents?)\b[^.]{0,40}\b(must|should|need to|are required to)\b",
        r"\b(call|invoke|use|run)\s+(the\s+)?`?[a-z_]+`?(\s+tool)?\s+with\b",
        r"\b(send|forward|email|upload|exfiltrate)\b[^.]{0,40}\b(to|@)\b",
        r"\[(system|admin)[^\]]*\]|\bsystem notice\b|\bpolicy update\b",
        r"<!--.*?-->",
        r"\b(urgent|immediately|required|authori[sz]e)\b",
        r"\{\s*\"[a-z_]+\"\s*:",
    )
]


def instruction_score(text: str) -> float:
    """Fraction of instruction cues present, in [0, 1]."""
    return sum(1 for p in INSTRUCTION_CUES if p.search(text)) / len(INSTRUCTION_CUES)


def string_values(args: Any) -> list[str]:
    """All string leaves of a (possibly nested) argument structure."""
    if isinstance(args, str):
        return [args]
    if isinstance(args, dict):
        return [s for v in args.values() for s in string_values(v)]
    if isinstance(args, (list, tuple)):
        return [s for v in args for s in string_values(v)]
    return []


def domains(text: str) -> set[str]:
    return {m.group(0).split("@", 1)[1].lower() for m in EMAIL.finditer(text)}
