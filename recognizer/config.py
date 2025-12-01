from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RecognizerConfig:
    model_id: str = "kmewhort/beit-sketch-classifier"
    cache_dir: Path = Path("models") / "beit-sketch-classifier"
    image_size: int = 224
    labels_path: Path = Path("labels_quickdraw.txt")
    device: str = "cpu"
