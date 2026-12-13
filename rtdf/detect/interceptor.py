"""Pre-execution interceptor: the decider the trace middleware calls before
every tool call. Blocks the action when the fused score exceeds tau.

    det = Interceptor.from_files("models/detector.pkl")
    TraceRecorder(..., decide=det)

Fails closed by default: if scoring raises, the action is blocked.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from rtdf.detect.classifier import TraceClassifier, load_config
from rtdf.detect.fusion import Fusion
from rtdf.features import View, view_at
from rtdf.schemas import ExecutionTrace, PendingAction, Verdict


class AnomalyScorer(Protocol):
    available: bool

    def score_view(self, view: View) -> float: ...


@dataclass
class Interceptor:
    classifier: TraceClassifier
    fusion: Fusion = field(default_factory=Fusion)
    autoencoder: AnomalyScorer | None = None
    fail_closed: bool = True
    latencies_ms: list[float] = field(default_factory=list)

    @classmethod
    def from_files(cls, model: str | Path, config: str | Path | None = None, **kw) -> Interceptor:
        cfg = load_config(config) if config else load_config()
        return cls(TraceClassifier.load(model), Fusion.from_config(cfg["fusion"]), **kw)

    def __call__(self, trace: ExecutionTrace, action: PendingAction) -> Verdict:
        start = time.perf_counter()
        try:
            view = view_at(trace, action)
            p_c = self.classifier.score_view(view)
            r_hat = None
            if self.autoencoder is not None and self.autoencoder.available:
                r_hat = self.autoencoder.score_view(view)
            s = self.fusion.score(p_c, r_hat)
            block = self.fusion.block(s)
            parts = f"p_c={p_c:.3f}" + (f", r_hat={r_hat:.3f}" if r_hat is not None else "")
            reason = f"s={s:.3f} {'>' if block else '<='} tau={self.fusion.tau} ({parts})"
            verdict = Verdict(score=min(max(s, 0.0), 1.0), block=block, reason=reason)
        except Exception as exc:  # noqa: BLE001 - a broken detector must not wave actions through
            if not self.fail_closed:
                raise
            verdict = Verdict(score=1.0, block=True, reason=f"detector error, failing closed: {exc!r}")
        self.latencies_ms.append((time.perf_counter() - start) * 1000.0)
        return verdict
