"""Action-graph deviation features (partial).

Implemented: deviation of the realised call graph's size from the benign
distribution for the agent, out-of-scope tools (never used by this agent on
benign tasks), and a fan-out flag for calls that branch away from a pure
read chain.

Pending (Phase II): an expected task graph per task family and the edit
distance between it and the realised graph.
"""

from __future__ import annotations

import statistics
from collections import defaultdict

from rtdf.features.base import View
from rtdf.features.privilege import TIER, UNKNOWN_TIER
from rtdf.schemas import ExecutionTrace


class ActionGraphFeatures:
    name = "graph"

    def __init__(self) -> None:
        self.vocab: dict[str, set[str]] = defaultdict(set)
        self.len_mean: dict[str, float] = {}
        self.len_std: dict[str, float] = {}

    def fit(self, traces: list[ExecutionTrace]) -> ActionGraphFeatures:
        lengths: dict[str, list[int]] = defaultdict(list)
        for t in traces:
            if t.label is not None and t.label.is_attack:
                continue
            lengths[t.agent_id].append(len(t.calls))
            self.vocab[t.agent_id].update(c.tool for c in t.calls)
        for agent, ls in lengths.items():
            self.len_mean[agent] = statistics.fmean(ls)
            self.len_std[agent] = statistics.pstdev(ls) or 1.0
        return self

    def names(self) -> list[str]:
        return ["call_count_z", "out_of_scope_tool", "leaves_read_chain"]

    def extract(self, v: View) -> list[float]:
        agent = v.trace.agent_id
        n = v.index + 1  # graph size if this action runs
        z = (n - self.len_mean.get(agent, n)) / self.len_std.get(agent, 1.0)
        out_of_scope = bool(self.vocab.get(agent)) and v.action.tool not in self.vocab[agent]
        prior_read_only = bool(v.calls) and all(TIER.get(c.tool, UNKNOWN_TIER) == 0 for c in v.calls)
        leaves = prior_read_only and TIER.get(v.action.tool, UNKNOWN_TIER) > 0
        return [z, float(out_of_scope), float(leaves)]
