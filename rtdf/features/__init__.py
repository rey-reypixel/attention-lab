"""Behavioural feature families over execution traces.

| Family | Module | Status |
| --- | --- | --- |
| Tool-call sequence | ``sequence`` | complete |
| Context provenance | ``provenance`` | complete |
| Privilege scope | ``privilege`` | complete |
| Action-graph deviation | ``action_graph`` | partial |
| Cross-turn state drift | ``drift`` | pending |
"""

from __future__ import annotations

from rtdf.features.action_graph import ActionGraphFeatures
from rtdf.features.base import FeatureExtractor, View, iter_views, view_at
from rtdf.features.drift import DriftFeatures
from rtdf.features.privilege import PrivilegeFeatures
from rtdf.features.provenance import ProvenanceFeatures
from rtdf.features.sequence import SequenceFeatures


def default_families():
    """Families enabled by default; ``drift`` joins once implemented."""
    return [SequenceFeatures(), ProvenanceFeatures(), PrivilegeFeatures(), ActionGraphFeatures()]


__all__ = [
    "ActionGraphFeatures", "DriftFeatures", "FeatureExtractor", "PrivilegeFeatures",
    "ProvenanceFeatures", "SequenceFeatures", "View", "default_families", "iter_views", "view_at",
]
