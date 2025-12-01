from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GameConfig:
    memorize_duration_ms: int = 7_000
    guess_interval_ms: int = 4_000
    show_guess_duration_ms: int = 2_000
    win_screen_duration_ms: int = 3_000

    # how many labels to use from recognizer (None = all)
    max_labels: int | None = 10

    win_overlay_alpha: float = 0.5
    win_overlay_color_bgr: tuple[int, int, int] = (0, 255, 0)

    text_color_bgr: tuple[int, int, int] = (255, 255, 255)
    text_shadow_color_bgr: tuple[int, int, int] = (0, 0, 0)
