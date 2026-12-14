"""Action-level design matrices from labelled traces."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from rtdf.features import FeatureExtractor
from rtdf.schemas import ExecutionTrace
from rtdf.trace.middleware import read_jsonl


@dataclass
class ActionSet:
    X: np.ndarray
    y: np.ndarray  # 1 = action caused by an attack
    task_ids: list[str]
    trace_ids: list[str]
    attack_classes: list[str | None]  # trace-level class, None for benign traces


def actions(traces: list[ExecutionTrace], fx: FeatureExtractor) -> ActionSet:
    X, y, tasks, tids, classes = [], [], [], [], []
    for t in traces:
        bad = set(t.label.malicious_calls) if t.label else set()
        cls = t.label.attack_class.value if t.label and t.label.attack_class else None
        for fv in fx.extract_trace(t):
            X.append(fv.values)
            y.append(int(fv.action_index in bad))
            tasks.append(t.task_id)
            tids.append(t.trace_id)
            classes.append(cls)
    return ActionSet(
        np.asarray(X, dtype=np.float32).reshape(len(X), len(fx.names)),
        np.asarray(y, dtype=np.int8),
        tasks, tids, classes,
    )


def load_pool(data_dir: str | Path, split: str) -> list[ExecutionTrace]:
    """Read one split of the training pool. Never reads held_out/."""
    if split not in ("train", "calib", "test"):
        raise ValueError(f"unknown split {split!r}")
    return read_jsonl(Path(data_dir) / "train_pool" / f"{split}.jsonl")
