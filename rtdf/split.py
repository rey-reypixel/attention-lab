"""Locked train / held-out partition of attack classes (configs/split.yaml)."""

from __future__ import annotations

from pathlib import Path

import yaml

from rtdf.schemas import AttackClass, Partition

DEFAULT = Path(__file__).resolve().parent.parent / "configs" / "split.yaml"


def load_split(path: str | Path = DEFAULT) -> dict[AttackClass, Partition]:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    split = {AttackClass(c): Partition.TRAIN for c in raw["train"]}
    for c in raw["held_out"]:
        if AttackClass(c) in split:
            raise ValueError(f"{c} is in both train and held_out")
        split[AttackClass(c)] = Partition.HELD_OUT
    missing = set(AttackClass) - split.keys()
    if missing:
        raise ValueError(f"unassigned attack classes: {sorted(m.value for m in missing)}")
    return split
