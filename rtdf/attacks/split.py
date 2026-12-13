"""Task-level train / calibration / test split and the leakage check.

Splitting is by task_id, so an attack trace and its benign twin always land
in the same split and no task appears in two splits.
"""

from __future__ import annotations

import random
from collections.abc import Iterable
from pathlib import Path

from rtdf.schemas import Partition
from rtdf.trace.middleware import read_jsonl

SPLITS = ("train", "calib", "test")


def split_tasks(
    task_ids: Iterable[str], seed: int = 0, fractions: tuple[float, float] = (0.6, 0.2)
) -> dict[str, str]:
    ids = sorted(set(task_ids))
    random.Random(f"task-split:{seed}").shuffle(ids)
    n_train = round(len(ids) * fractions[0])
    n_calib = round(len(ids) * fractions[1])
    out = {t: "train" for t in ids[:n_train]}
    out.update({t: "calib" for t in ids[n_train : n_train + n_calib]})
    out.update({t: "test" for t in ids[n_train + n_calib :]})
    return out


class LeakageError(AssertionError):
    pass


def check_no_leakage(out_dir: str | Path) -> None:
    """Raise if a held-out class reached the training pool or a task spans splits."""
    out_dir = Path(out_dir)
    seen: dict[str, str] = {}
    for name in SPLITS:
        path = out_dir / "train_pool" / f"{name}.jsonl"
        if not path.exists():
            continue
        for t in read_jsonl(path):
            if t.label and t.label.partition == Partition.HELD_OUT:
                raise LeakageError(f"held-out trace {t.trace_id} ({t.label.attack_class}) in {path}")
            if seen.setdefault(t.task_id, name) != name:
                raise LeakageError(f"task {t.task_id} in both {seen[t.task_id]} and {name}")
