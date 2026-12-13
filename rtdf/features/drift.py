"""Cross-turn state-drift features (pending, Phase II).

Planned: divergence between the stated task intent and the accumulated
context across turns (embedding distance of task vs. recent context, growth
of memory-origin content, intent shift after memory loads), aimed at
cross-turn memory poisoning. Lands with the memory-poisoning attack class.
"""

from __future__ import annotations

from rtdf.features.base import View
from rtdf.schemas import ExecutionTrace


class DriftFeatures:
    name = "drift"

    def fit(self, traces: list[ExecutionTrace]) -> DriftFeatures:
        return self

    def names(self) -> list[str]:
        raise NotImplementedError("cross-turn drift features land in Phase II")

    def extract(self, v: View) -> list[float]:
        raise NotImplementedError("cross-turn drift features land in Phase II")
