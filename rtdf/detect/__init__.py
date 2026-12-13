"""Detection model and runtime interceptor.

| Component | Module | Status |
| --- | --- | --- |
| XGBoost training pipeline | ``classifier`` | complete |
| Score fusion, Eq. (4.1) | ``fusion`` | complete |
| Pre-execution block hook | ``interceptor`` | complete |
| Benign-only autoencoder | ``autoencoder`` | pending |
"""

from rtdf.detect.fusion import Fusion

__all__ = ["Fusion"]
