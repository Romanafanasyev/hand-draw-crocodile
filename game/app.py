from __future__ import annotations

import time

import cv2

from drawing.config import APP_CONFIG, AppConfig
from drawing.gestures import GestureEngine, ToolCommand, CommandType
from drawing.painter import Painter
from game import CrocodileGameEngine, GameConfig, GameOverlayRenderer
from game.state import GamePhase
from recognizer import QuickDrawBeitRecognizer, RecognizerConfig


class CrocodileGameApp:
    def __init__(self) -> None:
        self._app_config: AppConfig = APP_CONFIG

        self._gesture_engine = GestureEngine(self._app_config)

        self._cap = cv2.VideoCapture(self._app_config.camera.index)
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._app_config.camera.width)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._app_config.camera.height)
        self._cap.set(cv2.CAP_PROP_FPS, self._app_config.camera.fps)

        ok, frame = self._cap.read()
        if not ok or frame is None:
            self._cap.release()
            raise RuntimeError("Unable to read from camera")

        height, width = frame.shape[:2]
        self._painter = Painter((height, width), self._app_config)

        recognizer_config = RecognizerConfig()
        recognizer = QuickDrawBeitRecognizer(recognizer_config)

        game_config = GameConfig()
        self._game_engine = CrocodileGameEngine(recognizer, game_config)
        self._overlay_renderer = GameOverlayRenderer(game_config)

        now_ms = self._now_ms()
        self._game_engine.start_new_round(now_ms)

    def run(self) -> None:
        while True:
            ok, frame = self._cap.read()
            if not ok or frame is None:
                break

            command = self._gesture_engine.process_frame(frame)

            if self._game_engine.phase == GamePhase.MEMORIZE_TARGET:
                effective_command = ToolCommand(CommandType.NONE)
            else:
                effective_command = command

            frame_with_drawing = self._painter.apply_command(effective_command, frame)

            canvas = self._painter.get_canvas()
            now_ms = self._now_ms()

            overlay_info = self._game_engine.update(now_ms, canvas)

            if overlay_info.should_clear_canvas:
                self._painter.clear_canvas()
                canvas = self._painter.get_canvas()

            final_frame = self._overlay_renderer.apply(frame_with_drawing, overlay_info)

            cv2.imshow("Hand Draw - Crocodile", final_frame)
            key = cv2.waitKey(1) & 0xFF
            if key == 27:
                break

        self._cap.release()
        cv2.destroyAllWindows()

    @staticmethod
    def _now_ms() -> int:
        return int(time.monotonic() * 1000)
