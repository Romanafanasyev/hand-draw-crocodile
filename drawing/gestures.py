# drawing/gestures.py
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import Optional, Sequence, Tuple, List

import cv2
import mediapipe as mp
import numpy as np
import math

from .config import AppConfig


class CommandType(Enum):
    NONE = auto()
    DRAW = auto()
    CLEAR_CANVAS = auto()
    NEXT_COLOR = auto()
    PREV_COLOR = auto()


@dataclass
class ToolCommand:
    type: CommandType
    point: Optional[Tuple[int, int]] = None
    brush_thickness: Optional[float] = None


class GestureEngine:
    def __init__(self, config: AppConfig) -> None:
        self._config = config

        BaseOptions = mp.tasks.BaseOptions
        GestureRecognizer = mp.tasks.vision.GestureRecognizer
        GestureRecognizerOptions = mp.tasks.vision.GestureRecognizerOptions
        RunningMode = mp.tasks.vision.RunningMode

        base_options = BaseOptions(
            model_asset_path=str(config.gesture_model.model_path)
        )
        options = GestureRecognizerOptions(
            base_options=base_options,
            running_mode=RunningMode.VIDEO,
            num_hands=config.gesture_model.max_hands,
            min_hand_detection_confidence=config.gesture_model.min_score,
            min_hand_presence_confidence=config.gesture_model.min_score,
            min_tracking_confidence=config.gesture_model.min_score,
        )
        self._recognizer = GestureRecognizer.create_from_options(options)

        self._frame_timestamp_ms: int = 0

        self._last_palm_center_x: Optional[float] = None
        self._last_palm_time_ms: Optional[int] = None
        self._last_swipe_time_ms: int = 0
        self._swipe_accum_dx: float = 0.0

        self._two_palms_start_ms: Optional[int] = None

    def process_frame(self, frame_bgr: np.ndarray) -> ToolCommand:
        self._frame_timestamp_ms += int(1000 / self._config.camera.fps)

        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb,
        )
        result = self._recognizer.recognize_for_video(
            mp_image,
            self._frame_timestamp_ms,
        )

        if result is None or not result.hand_landmarks:
            self._reset_state_on_no_hands()
            return ToolCommand(CommandType.NONE)

        hand_landmarks_list = result.hand_landmarks
        gestures_list = result.gestures or []

        frame_height, frame_width = frame_bgr.shape[:2]
        now_ms = self._frame_timestamp_ms

        labels: List[str] = []
        scores: List[float] = []
        centers: List[Tuple[float, float]] = []
        hand_heights: List[float] = []

        for i, hand_landmarks in enumerate(hand_landmarks_list):
            if gestures_list and i < len(gestures_list) and gestures_list[i]:
                top_category = gestures_list[i][0]
                label = top_category.category_name
                score = top_category.score
            else:
                label = "None"
                score = 0.0

            labels.append(label)
            scores.append(score)

            xs = [lm.x for lm in hand_landmarks]
            ys = [lm.y for lm in hand_landmarks]
            center_x = float(sum(xs) / len(xs))
            center_y = float(sum(ys) / len(ys))
            centers.append((center_x, center_y))

            hand_height = max(ys) - min(ys)
            hand_heights.append(hand_height)

        clear_cmd = self._maybe_clear_two_palms(labels, scores, now_ms)
        if clear_cmd is not None:
            return clear_cmd

        swipe_cmd = self._maybe_swipe(labels, centers, now_ms)
        if swipe_cmd is not None:
            return swipe_cmd

        single_clear_cmd = self._maybe_single_clear(labels, scores)
        if single_clear_cmd is not None:
            return single_clear_cmd

        primary_index = 0
        primary_landmarks = hand_landmarks_list[primary_index]
        primary_label = labels[primary_index]
        primary_score = scores[primary_index]
        primary_height = hand_heights[primary_index]

        draw_cmd = self._build_draw_or_idle(
            primary_landmarks,
            primary_label,
            primary_score,
            primary_height,
            frame_width,
            frame_height,
        )
        return draw_cmd

    def _reset_state_on_no_hands(self) -> None:
        self._last_palm_center_x = None
        self._last_palm_time_ms = None
        self._two_palms_start_ms = None
        self._swipe_accum_dx = 0.0

    def _maybe_clear_two_palms(
        self,
        labels: Sequence[str],
        scores: Sequence[float],
        now_ms: int,
    ) -> Optional[ToolCommand]:
        cfg = self._config.gestures
        min_score = self._config.gesture_model.min_score

        open_palms = [
            i
            for i, (label, score) in enumerate(zip(labels, scores))
            if label == "Open_Palm" and score >= min_score
        ]

        if len(open_palms) < 2:
            self._two_palms_start_ms = None
            return None

        if self._two_palms_start_ms is None:
            self._two_palms_start_ms = now_ms
            return None

        if now_ms - self._two_palms_start_ms >= cfg.clear_hold_ms:
            self._two_palms_start_ms = None
            return ToolCommand(CommandType.CLEAR_CANVAS)

        return None

    def _maybe_swipe(
        self,
        labels: Sequence[str],
        centers: Sequence[Tuple[float, float]],
        now_ms: int,
    ) -> Optional[ToolCommand]:
        cfg = self._config.gestures

        if now_ms - self._last_swipe_time_ms < cfg.swipe_cooldown_ms:
            return None

        open_palm_indices = [
            i for i, label in enumerate(labels) if label == "Open_Palm"
        ]
        if len(open_palm_indices) != 1:
            self._last_palm_center_x = None
            self._last_palm_time_ms = None
            self._swipe_accum_dx = 0.0
            return None

        idx = open_palm_indices[0]
        center_x, _ = centers[idx]

        if self._last_palm_center_x is None:
            self._last_palm_center_x = center_x
            self._last_palm_time_ms = now_ms
            self._swipe_accum_dx = 0.0
            return None

        dx = center_x - self._last_palm_center_x
        self._last_palm_center_x = center_x
        self._last_palm_time_ms = now_ms
        self._swipe_accum_dx += dx

        threshold = self._config.gestures.swipe_distance_threshold
        if abs(self._swipe_accum_dx) < threshold:
            return None

        direction_dx = self._swipe_accum_dx
        self._swipe_accum_dx = 0.0
        self._last_swipe_time_ms = now_ms
        self._last_palm_center_x = None
        self._last_palm_time_ms = None

        if direction_dx > 0.0:
            return ToolCommand(CommandType.NEXT_COLOR)
        return ToolCommand(CommandType.PREV_COLOR)

    def _maybe_single_clear(
        self,
        labels: Sequence[str],
        scores: Sequence[float],
    ) -> Optional[ToolCommand]:
        min_score = self._config.gesture_model.min_score
        for label, score in zip(labels, scores):
            if label == "Victory" and score >= min_score:
                self._two_palms_start_ms = None
                self._last_palm_center_x = None
                self._last_palm_time_ms = None
                self._swipe_accum_dx = 0.0
                return ToolCommand(CommandType.CLEAR_CANVAS)
        return None

    def _build_draw_or_idle(
            self,
            landmarks: Sequence,
            label: str,
            score: float,
            hand_height: float,
            frame_width: int,
            frame_height: int,
    ) -> ToolCommand:
        min_score = self._config.gesture_model.min_score

        # 1) Явная ладонь или Victory от модели -> не рисуем (или чистим выше)
        if label == "Open_Palm" and score >= min_score:
            return ToolCommand(CommandType.NONE)

        if label == "Victory" and score >= min_score:
            # очистка уже обрабатывается в _maybe_single_clear
            return ToolCommand(CommandType.NONE)

        # 2) Кулак: либо модель уверенно дала Closed_Fist,
        # либо по геометрии видно, что все пальцы согнуты.
        is_model_fist = label == "Closed_Fist" and score >= min_score
        is_geom_fist = self._all_fingers_folded(landmarks)

        if is_model_fist or is_geom_fist:
            return ToolCommand(CommandType.NONE)

        # 3) Во всех остальных случаях просто рисуем по кончику указательного
        tip = landmarks[8]
        x_px = int(tip.x * frame_width)
        y_px = int(tip.y * frame_height)
        thickness = self._compute_brush_thickness(hand_height)

        return ToolCommand(
            type=CommandType.DRAW,
            point=(x_px, y_px),
            brush_thickness=thickness,
        )

    def _all_fingers_folded(self, landmarks: Sequence) -> bool:
        # wrist
        wrist = landmarks[0]
        # pairs (tip, base) for fingers
        finger_indices = {
            "thumb": (4, 2),
            "index": (8, 5),
            "middle": (12, 9),
            "ring": (16, 13),
            "pinky": (20, 17),
        }

        # norm the distance with the total hand height
        ys = [lm.y for lm in landmarks]
        hand_height = max(ys) - min(ys)
        if hand_height <= 1e-6:
            return False

        folded_count = 0
        for name, (tip_idx, base_idx) in finger_indices.items():
            tip = landmarks[tip_idx]
            base = landmarks[base_idx]

            tip_dist = math.hypot(tip.x - wrist.x, tip.y - wrist.y) / hand_height
            base_dist = math.hypot(base.x - wrist.x, base.y - wrist.y) / hand_height

            # the finger is bent if its not far from the wrist
            if tip_dist < base_dist * 1.05:
                folded_count += 1

        # if almost all fingers are bent, we call it a fist
        return folded_count >= 4


    def _compute_brush_thickness(self, hand_height: float) -> float:
        cfg = self._config.brush
        h = max(min(hand_height, 0.5), 0.1)
        ratio = (h - 0.1) / (0.5 - 0.1)
        return float(cfg.thickness_min + ratio * (cfg.thickness_max - cfg.thickness_min))
