from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

import cv2
import numpy as np

from .config import AppConfig
from .gestures import ToolCommand, CommandType


@dataclass
class PainterState:
    canvas: np.ndarray
    last_point: Optional[Tuple[int, int]]
    brush_thickness: float
    color_index: int


class Painter:
    def __init__(self, frame_size: Tuple[int, int], config: AppConfig) -> None:
        self._config = config
        height, width = frame_size
        canvas = np.zeros((height, width, 3), dtype=np.uint8)
        self._state = PainterState(
            canvas=canvas,
            last_point=None,
            brush_thickness=float(config.brush.thickness_min),
            color_index=0,
        )

    def apply_command(self, command: ToolCommand, frame_bgr: np.ndarray) -> np.ndarray:
        if command.type is not CommandType.DRAW:
            self._state.last_point = None

        if command.type == CommandType.CLEAR_CANVAS:
            self.clear_canvas()

        elif command.type == CommandType.NEXT_COLOR:
            colors_count = len(self._config.brush.colors)
            if colors_count > 0:
                self._state.color_index = (self._state.color_index + 1) % colors_count
            self._state.last_point = None

        elif command.type == CommandType.PREV_COLOR:
            colors_count = len(self._config.brush.colors)
            if colors_count > 0:
                self._state.color_index = (self._state.color_index - 1) % colors_count
            self._state.last_point = None

        if command.type == CommandType.DRAW:
            self._draw_stroke(command)

        blended = frame_bgr.copy()
        mask = self._state.canvas.any(axis=2)
        blended[mask] = self._state.canvas[mask]

        self._draw_ui(blended)
        return blended

    def get_canvas(self) -> np.ndarray:
        """Return a copy of the current drawing canvas without camera image."""
        return self._state.canvas.copy()

    def clear_canvas(self) -> None:
        """Clear the drawing canvas and reset stroke continuity."""
        self._state.canvas[:] = 0
        self._state.last_point = None

    def _draw_stroke(self, command: ToolCommand) -> None:
        if command.point is None or command.brush_thickness is None:
            return

        thickness_alpha = self._config.brush.thickness_smoothing
        target = float(command.brush_thickness)
        self._state.brush_thickness = (
            (1.0 - thickness_alpha) * self._state.brush_thickness
            + thickness_alpha * target
        )

        pt = command.point
        if self._state.last_point is None:
            self._state.last_point = pt

        color = self._config.brush.colors[self._state.color_index]
        cv2.line(
            self._state.canvas,
            self._state.last_point,
            pt,
            color=color,
            thickness=int(round(self._state.brush_thickness)),
            lineType=cv2.LINE_AA,
        )
        self._state.last_point = pt

    def _draw_ui(self, frame: np.ndarray) -> None:
        color = self._config.brush.colors[self._state.color_index]
        rect_w, rect_h = 80, 30
        margin = 10

        cv2.rectangle(
            frame,
            (margin, margin),
            (margin + rect_w, margin + rect_h),
            color,
            thickness=-1,
        )
        cv2.rectangle(
            frame,
            (margin, margin),
            (margin + rect_w, margin + rect_h),
            (0, 0, 0),
            thickness=2,
        )
