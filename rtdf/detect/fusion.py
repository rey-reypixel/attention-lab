"""Score fusion and block decision, Eq. (4.1):

    s(t) = alpha * p_c(t) + (1 - alpha) * r_hat(t)
    block(t) = 1 if s(t) > tau else 0

``p_c`` is the classifier's attack probability and ``r_hat`` the normalised
autoencoder reconstruction error, both in [0, 1]. When no autoencoder score
is available (Phase I), s(t) = p_c(t).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Fusion:
    alpha: float = 0.7
    tau: float = 0.5

    def __post_init__(self) -> None:
        if not 0.0 <= self.alpha <= 1.0:
            raise ValueError(f"alpha must be in [0, 1], got {self.alpha}")
        if not 0.0 <= self.tau <= 1.0:
            raise ValueError(f"tau must be in [0, 1], got {self.tau}")

    @classmethod
    def from_config(cls, cfg: dict) -> Fusion:
        return cls(alpha=float(cfg["alpha"]), tau=float(cfg["tau"]))

    def score(self, p_c: float, r_hat: float | None = None) -> float:
        for name, v in (("p_c", p_c), ("r_hat", r_hat)):
            if v is not None and not 0.0 <= v <= 1.0:
                raise ValueError(f"{name} must be in [0, 1], got {v}")
        if r_hat is None:
            return p_c
        return self.alpha * p_c + (1.0 - self.alpha) * r_hat

    def block(self, s: float) -> bool:
        return s > self.tau
