# drawing/config.py
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Tuple


ColorBGR = Tuple[int, int, int]


@dataclass(frozen=True)
class CameraConfig:
    index: int = 0
    width: int = 1280
    height: int = 720
    fps: int = 30


@dataclass(frozen=True)
class GestureModelConfig:
    model_path: Path = Path("models/gesture_recognizer.task")
    min_score: float = 0.6
    max_hands: int = 2


@dataclass(frozen=True)
class BrushConfig:
    colors: List[ColorBGR] = field(
        default_factory=lambda: [
            (0, 0, 255),      # red
            (0, 255, 0),      # green
            (255, 0, 0),      # blue
            (0, 255, 255),    # yellow
            (255, 0, 255),    # magenta
            (255, 255, 255),  # white
        ]
    )
    thickness_min: int = 4
    thickness_max: int = 26
    thickness_smoothing: float = 0.35


@dataclass(frozen=True)
class GestureTuningConfig:
    swipe_distance_threshold: float = 0.15  # normalized X delta for swipe
    swipe_cooldown_ms: int = 700
    clear_hold_ms: int = 900               # time with 2 open palms to clear


@dataclass(frozen=True)
class AppVisualConfig:
    background_alpha: float = 0.7  # how strong drawn strokes are over camera


@dataclass(frozen=True)
class AppConfig:
    camera: CameraConfig = CameraConfig()
    gesture_model: GestureModelConfig = GestureModelConfig()
    brush: BrushConfig = BrushConfig()
    gestures: GestureTuningConfig = GestureTuningConfig()
    visuals: AppVisualConfig = AppVisualConfig()


APP_CONFIG = AppConfig()
