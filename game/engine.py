from __future__ import annotations

import random
from typing import Sequence

import numpy as np

from recognizer import SketchRecognizer
from recognizer.preprocessing import is_canvas_empty

from .config import GameConfig
from .state import GamePhase, GameState, GuessOverlayInfo


class CrocodileGameEngine:
    def __init__(self, recognizer: SketchRecognizer, config: GameConfig) -> None:
        self._recognizer = recognizer
        self._config = config

        labels = list(recognizer.labels)
        if not labels:
            raise ValueError("Recognizer must expose at least one label")

        max_labels = self._config.max_labels
        if max_labels is not None and 0 < max_labels < len(labels):
            indices = random.sample(range(len(labels)), min(max_labels, len(labels)))
            indices.sort()
            labels = [labels[i] for i in indices]

        self._labels: Sequence[str] = labels
        self._allowed_labels = set(labels)

        self._state: GameState | None = None

    @property
    def phase(self) -> GamePhase:
        if self._state is None:
            return GamePhase.MEMORIZE_TARGET
        return self._state.phase

    def start_new_round(self, now_ms: int) -> None:
        target_label = random.choice(self._labels)
        self._state = GameState(
            target_label=target_label,
            phase=GamePhase.MEMORIZE_TARGET,
            phase_started_ms=now_ms,
            next_inference_ms=now_ms + self._config.guess_interval_ms,
        )

    def update(self, now_ms: int, canvas_bgr: np.ndarray) -> GuessOverlayInfo:
        if self._state is None:
            self.start_new_round(now_ms)

        assert self._state is not None
        state = self._state

        should_clear_canvas = False

        if state.phase == GamePhase.MEMORIZE_TARGET:
            elapsed = now_ms - state.phase_started_ms
            remaining = max(self._config.memorize_duration_ms - elapsed, 0)
            if remaining <= 0:
                state.phase = GamePhase.DRAWING
                state.phase_started_ms = now_ms
                state.current_guess = None
                state.last_guess_correct = False
                state.used_guesses.clear()
                state.next_inference_ms = now_ms + self._config.guess_interval_ms
                should_clear_canvas = True

            return GuessOverlayInfo(
                phase=state.phase,
                target_label=state.target_label,
                target_ms_left=remaining if remaining > 0 else 0,
                should_clear_canvas=should_clear_canvas,
            )

        if state.phase == GamePhase.DRAWING:
            if now_ms >= state.next_inference_ms and not is_canvas_empty(canvas_bgr):
                label = self._infer_next_guess(canvas_bgr)
                if label is not None:
                    state.current_guess = label
                    state.used_guesses.add(label)

                    if label == state.target_label:
                        state.phase = GamePhase.WIN
                        state.phase_started_ms = now_ms
                        state.last_guess_correct = True
                    else:
                        state.phase = GamePhase.SHOW_GUESS
                        state.phase_started_ms = now_ms
                        state.last_guess_correct = False

                state.next_inference_ms = now_ms + self._config.guess_interval_ms

            return GuessOverlayInfo(
                phase=state.phase,
            )

        if state.phase == GamePhase.SHOW_GUESS:
            elapsed = now_ms - state.phase_started_ms
            remaining = max(self._config.show_guess_duration_ms - elapsed, 0)

            if remaining <= 0:
                state.phase = GamePhase.DRAWING
                state.phase_started_ms = now_ms
                return GuessOverlayInfo(
                    phase=state.phase,
                )

            return GuessOverlayInfo(
                phase=state.phase,
                guess_label=state.current_guess,
                guess_ms_left=remaining,
            )

        if state.phase == GamePhase.WIN:
            elapsed = now_ms - state.phase_started_ms
            remaining = max(self._config.win_screen_duration_ms - elapsed, 0)

            if remaining <= 0:
                self.start_new_round(now_ms)
                assert self._state is not None
                return GuessOverlayInfo(
                    phase=self._state.phase,
                    target_label=self._state.target_label,
                    target_ms_left=self._config.memorize_duration_ms,
                    should_clear_canvas=True,
                )

            return GuessOverlayInfo(
                phase=state.phase,
                win_label=state.target_label,
            )

        return GuessOverlayInfo(phase=state.phase)

    def _infer_next_guess(self, canvas_bgr: np.ndarray) -> str | None:
        assert self._state is not None

        total_labels = len(self._recognizer.labels)
        if total_labels <= 0:
            return None

        # Ask the recognizer for scores over all labels, then filter by allowed set.
        predictions = self._recognizer.predict(canvas_bgr, top_k=total_labels)

        allowed = self._allowed_labels
        used = self._state.used_guesses

        for prediction in predictions:
            label = prediction.label
            if label in allowed and label not in used:
                return label

        return None

