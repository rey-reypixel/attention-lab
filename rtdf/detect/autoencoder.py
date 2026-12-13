"""Benign-only autoencoder anomaly detector (pending, Phase II).

Planned: a small PyTorch MLP autoencoder trained only on benign action
feature vectors (standardised), with reconstruction error normalised to
[0, 1] against the calibration split's benign error distribution
(empirical CDF), giving r_hat(t) for Eq. (4.1). It is the component
expected to carry detection of held-out attack classes.

The interface is fixed now so the interceptor and fusion can be wired and
tested; ``available`` is False until it is implemented.
"""

from __future__ import annotations

from rtdf.features import View
from rtdf.schemas import ExecutionTrace


class BenignAutoencoder:
    available = False

    def fit(self, benign_traces: list[ExecutionTrace]) -> BenignAutoencoder:
        raise NotImplementedError("autoencoder lands in Phase II")

    def score_view(self, view: View) -> float:
        """Normalised reconstruction error r_hat in [0, 1]."""
        raise NotImplementedError("autoencoder lands in Phase II")
