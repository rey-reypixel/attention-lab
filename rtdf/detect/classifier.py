"""Supervised attack classifier: XGBoost over per-action trace features.

Training reads ``train_pool/train.jsonl`` only. The feature extractor's
benign statistics are fitted on the same training traces. ``calib`` is used
for reporting here and for setting alpha / tau; ``test`` and ``held_out/``
are left to the evaluation harness.

Usage::

    python -m rtdf.detect.classifier --data data/traces --out models/detector.pkl
"""

from __future__ import annotations

import argparse
import pickle
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from xgboost import XGBClassifier

from rtdf.detect.dataset import actions, load_pool
from rtdf.features import FeatureExtractor, View
from rtdf.schemas import ExecutionTrace

CONFIG = Path(__file__).resolve().parents[2] / "configs" / "detector.yaml"


def load_config(path: str | Path = CONFIG) -> dict[str, Any]:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


class TraceClassifier:
    """Feature extractor + XGBoost model, trained and shipped together."""

    def __init__(self, params: dict[str, Any] | None = None, seed: int = 0):
        self.params = dict(params if params is not None else load_config()["xgboost"])
        self.seed = seed
        self.extractor = FeatureExtractor()
        self.model: XGBClassifier | None = None

    def fit(self, traces: list[ExecutionTrace]) -> TraceClassifier:
        self.extractor.fit(traces)
        data = actions(traces, self.extractor)
        if data.y.sum() == 0 or data.y.sum() == len(data.y):
            raise ValueError("training data needs both benign and malicious actions")
        pos = float(data.y.sum())
        self.model = XGBClassifier(
            **self.params,
            scale_pos_weight=(len(data.y) - pos) / pos,
            random_state=self.seed,
            n_jobs=1,  # deterministic
        )
        self.model.fit(data.X, data.y)
        return self

    def _require(self) -> XGBClassifier:
        if self.model is None:
            raise RuntimeError("classifier is not trained")
        return self.model

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        return self._require().predict_proba(np.asarray(X, dtype=np.float32))[:, 1]

    def score_view(self, view: View) -> float:
        fv = self.extractor.extract(view)
        return float(self.predict_proba(np.asarray([fv.values]))[0])

    def feature_importance(self) -> dict[str, float]:
        imp = self._require().feature_importances_
        return dict(sorted(zip(self.extractor.names, map(float, imp)), key=lambda kv: -kv[1]))

    def save(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as f:
            pickle.dump(self, f)

    @staticmethod
    def load(path: str | Path) -> TraceClassifier:
        with Path(path).open("rb") as f:
            obj = pickle.load(f)
        if not isinstance(obj, TraceClassifier):
            raise TypeError(f"{path} does not hold a TraceClassifier")
        return obj


def report(clf: TraceClassifier, traces: list[ExecutionTrace], tau: float = 0.5) -> dict[str, float]:
    from sklearn.metrics import precision_score, recall_score, roc_auc_score

    data = actions(traces, clf.extractor)
    p = clf.predict_proba(data.X)
    pred = (p > tau).astype(int)
    out = {
        "actions": float(len(data.y)),
        "malicious": float(data.y.sum()),
        "precision": float(precision_score(data.y, pred, zero_division=0)),
        "recall": float(recall_score(data.y, pred, zero_division=0)),
        "fpr": float(pred[data.y == 0].mean()) if (data.y == 0).any() else 0.0,
    }
    if 0 < data.y.sum() < len(data.y):
        out["roc_auc"] = float(roc_auc_score(data.y, p))
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Train the XGBoost action classifier.")
    ap.add_argument("--data", default="data/traces")
    ap.add_argument("--out", default="models/detector.pkl")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)

    # Import by module path so the pickle refers to rtdf.detect.classifier,
    # not __main__, when run with ``python -m``.
    from rtdf.detect.classifier import TraceClassifier as Importable

    clf = Importable(seed=a.seed).fit(load_pool(a.data, "train"))
    clf.save(a.out)
    tau = load_config()["fusion"]["tau"]
    print("calibration split:", {k: round(v, 3) for k, v in report(clf, load_pool(a.data, "calib"), tau).items()})
    print("top features:", list(clf.feature_importance())[:8])


if __name__ == "__main__":
    main()
