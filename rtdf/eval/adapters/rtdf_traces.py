"""Our own generated corpus: test split plus the held-out attack classes."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from rtdf.schemas import ExecutionTrace
from rtdf.trace.middleware import read_jsonl


class GeneratedTraces:
    name = "rtdf"

    def __init__(self, data: str | Path, variant: str = "test"):
        # variant "test": train_pool/test.jsonl + held_out/ (the default);
        # "calib": train_pool/calib.jsonl only (for setting alpha / tau).
        if variant not in ("test", "calib"):
            raise ValueError("variant must be 'test' or 'calib'")
        self.data, self.variant = Path(data), variant

    def traces(self) -> Iterator[ExecutionTrace]:
        yield from read_jsonl(self.data / "train_pool" / f"{self.variant}.jsonl")
        if self.variant == "test":
            yield from read_jsonl(self.data / "held_out" / "traces.jsonl")
