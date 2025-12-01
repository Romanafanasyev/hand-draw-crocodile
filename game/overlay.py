from __future__ import annotations

from typing import Tuple

import cv2
import numpy as np

from .config import GameConfig
from .state import GamePhase, GuessOverlayInfo


class GameOverlayRenderer:
    def __init__(self, config: GameConfig) -> None:
        self._config = config

    def apply(self, frame_bgr: np.ndarray, info: GuessOverlayInfo) -> np.ndarray:
        frame = frame_bgr.copy()
        phase = info.phase

        if phase == GamePhase.MEMORIZE_TARGET:
            self._draw_target(frame, info)

        elif phase == GamePhase.SHOW_GUESS:
            self._draw_guess(frame, info)

        elif phase == GamePhase.WIN:
            self._draw_win(frame, info)

        return frame

    def _draw_target(self, frame: np.ndarray, info: GuessOverlayInfo) -> None:
        if not info.target_label:
            return
        h, w = frame.shape[:2]
        text = info.target_label

        seconds_left = (
            int(round((info.target_ms_left or 0) / 1000.0))
            if info.target_ms_left is not None
            else None
        )
        timer_text = f"{seconds_left}s" if seconds_left is not None else ""

        self._draw_centered_text(frame, text, (w // 2, h // 3))
        if timer_text:
            self._draw_centered_text(frame, timer_text, (w // 2, h // 3 + 60))

    def _draw_guess(self, frame: np.ndarray, info: GuessOverlayInfo) -> None:
        if not info.guess_label:
            return
        h, w = frame.shape[:2]
        text = f"{info.guess_label}?"

        self._draw_centered_text(frame, text, (w // 2, h // 3))

    def _draw_win(self, frame: np.ndarray, info: GuessOverlayInfo) -> None:
        h, w = frame.shape[:2]

        overlay = frame.copy()
        cv2.rectangle(
            overlay,
            (0, 0),
            (w, h),
            self._config.win_overlay_color_bgr,
            thickness=-1,
        )
        alpha = float(self._config.win_overlay_alpha)
        cv2.addWeighted(overlay, alpha, frame, 1.0 - alpha, 0, dst=frame)

        label = info.win_label or ""
        win_text = "WIN!"
        self._draw_centered_text(frame, win_text, (w // 2, h // 3))
        if label:
            self._draw_centered_text(frame, label, (w // 2, h // 3 + 60))

    def _draw_centered_text(self, frame: np.ndarray, text: str, center: Tuple[int, int]) -> None:
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 1.4
        thickness = 3

        (text_w, text_h), _ = cv2.getTextSize(text, font, font_scale, thickness)
        x = int(center[0] - text_w / 2)
        y = int(center[1] + text_h / 2)

        shadow_color = self._config.text_shadow_color_bgr
        cv2.putText(frame, text, (x + 2, y + 2), font, font_scale, shadow_color, thickness + 2, cv2.LINE_AA)

        color = self._config.text_color_bgr
        cv2.putText(frame, text, (x, y), font, font_scale, color, thickness, cv2.LINE_AA)
