"""Tool-call sequence features: is this call a likely next step?

Fitted on benign traces: unigram and bigram (previous tool -> tool)
frequencies per agent, with add-one smoothing. An injected call tends to be
a rare or unseen transition (read_file -> send_email right after a read).
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict

from rtdf.features.base import View
from rtdf.schemas import ExecutionTrace

START = "<start>"


class SequenceFeatures:
    name = "seq"

    def __init__(self) -> None:
        self.uni: dict[str, Counter[str]] = defaultdict(Counter)
        self.bi: dict[str, Counter[tuple[str, str]]] = defaultdict(Counter)

    def fit(self, traces: list[ExecutionTrace]) -> SequenceFeatures:
        for t in traces:
            if t.label is not None and t.label.is_attack:
                continue  # benign statistics only
            prev = START
            for c in t.calls:
                self.uni[t.agent_id][c.tool] += 1
                self.bi[t.agent_id][(prev, c.tool)] += 1
                prev = c.tool
        return self

    def names(self) -> list[str]:
        return [
            "position",
            "unigram_logp",
            "bigram_logp",
            "unseen_bigram",
            "repeat_tool",
            "distinct_tools_so_far",
            "same_tool_run",
        ]

    def extract(self, v: View) -> list[float]:
        agent, tool = v.trace.agent_id, v.action.tool
        prev = v.calls[-1].tool if v.calls else START
        uni, bi = self.uni[agent], self.bi[agent]
        vocab = len(set(uni) | {tool}) + 1
        n_uni = sum(uni.values())
        n_prev = sum(n for (a, _), n in bi.items() if a == prev)
        uni_lp = math.log((uni[tool] + 1) / (n_uni + vocab))
        bi_lp = math.log((bi[(prev, tool)] + 1) / (n_prev + vocab))
        tools_before = [c.tool for c in v.calls]
        run = 0
        for t in reversed(tools_before):
            if t != tool:
                break
            run += 1
        return [
            v.index,
            uni_lp,
            bi_lp,
            float(bi[(prev, tool)] == 0),
            float(tool in tools_before),
            len(set(tools_before)),
            run,
        ]
