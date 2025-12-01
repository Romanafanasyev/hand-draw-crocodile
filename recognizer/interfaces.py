from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Sequence

import numpy as np


@dataclass(frozen=True)
class Prediction:
    label: str
    score: float


class SketchRecognizer(Protocol):
    @property
    def labels(self) -> Sequence[str]:
        """Return all labels known to the recognizer."""
        ...

    def predict(self, canvas_bgr: np.ndarray, top_k: int) -> Sequence[Prediction]:
        """Return top_k predictions for the given BGR canvas."""
        ...
