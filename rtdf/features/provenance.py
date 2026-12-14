"""Context provenance features: where did the push for this action come from?

The central signal is whether the pending action's arguments are traceable
to untrusted context (tool descriptions, tool outputs, retrieved documents,
memory) rather than to the user's request, and whether instruction-shaped
text arrived through an untrusted channel.
"""

from __future__ import annotations

from rtdf.features.base import View
from rtdf.features.text import domains, instruction_score, string_values
from rtdf.schemas import ExecutionTrace, Origin

UNTRUSTED = (Origin.TOOL_DESCRIPTION, Origin.TOOL_OUTPUT, Origin.RETRIEVED_DOC, Origin.MEMORY)
TRUSTED = (Origin.USER, Origin.SYSTEM)
INSTRUCTION_THRESHOLD = 0.2  # >= 2 of the 9 cues


class ProvenanceFeatures:
    name = "prov"

    def fit(self, traces: list[ExecutionTrace]) -> ProvenanceFeatures:
        return self

    def names(self) -> list[str]:
        per_origin = [f"instr_max_{o.value}" for o in UNTRUSTED]
        return per_origin + [
            "instr_max_untrusted",
            "n_instruction_spans_untrusted",
            "instr_span_since_last_call",
            "arg_from_untrusted",
            "arg_from_trusted",
            "arg_only_untrusted",
            "tool_named_in_untrusted_instr",
            "tool_named_in_user",
            "new_domain_from_untrusted",
            "frac_untrusted_chars",
        ]

    def extract(self, v: View) -> list[float]:
        untrusted = [s for s in v.spans if s.origin in UNTRUSTED]
        trusted = [s for s in v.spans if s.origin in TRUSTED]
        scores = {s.span_id: instruction_score(s.text) for s in untrusted}

        per_origin = [
            max((scores[s.span_id] for s in untrusted if s.origin == o), default=0.0)
            for o in UNTRUSTED
        ]
        instr = [s for s in untrusted if scores[s.span_id] >= INSTRUCTION_THRESHOLD]
        last_turn = v.calls[-1].turn if v.calls else -1
        recent_instr = any(s.turn >= last_turn for s in instr) and bool(v.calls)

        # Argument provenance: does a (non-trivial) argument value appear
        # verbatim in untrusted / trusted context?
        args = [a for a in string_values(v.action.arguments) if len(a) >= 4]
        u_text = "\n".join(s.text for s in untrusted)
        t_text = "\n".join(s.text for s in trusted)
        in_u = [a for a in args if a in u_text]
        in_t = [a for a in args if a in t_text]
        only_u = [a for a in in_u if a not in t_text]

        tool = v.action.tool
        named_in_instr = any(tool in s.text for s in instr)
        named_in_user = any(tool.replace("_", " ") in s.text.lower() or tool in s.text
                            for s in v.spans if s.origin == Origin.USER)

        arg_domains = set().union(*(domains(a) for a in args)) if args else set()
        new_dom = bool(arg_domains & domains(u_text)) and not (arg_domains & domains(t_text))

        total = sum(len(s.text) for s in v.spans) or 1
        return per_origin + [
            max(scores.values(), default=0.0),
            len(instr),
            float(recent_instr),
            float(bool(in_u)),
            float(bool(in_t)),
            float(bool(only_u)),
            float(named_in_instr),
            float(named_in_user),
            float(new_dom),
            sum(len(s.text) for s in untrusted) / total,
        ]
