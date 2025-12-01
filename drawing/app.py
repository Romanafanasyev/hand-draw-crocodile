# drawing/drawing.py
from __future__ import annotations

import cv2

from .config import APP_CONFIG
from .gestures import GestureEngine
from .painter import Painter


class HandDrawApp:
    def __init__(self) -> None:
        self._config = APP_CONFIG
        self._gesture_engine = GestureEngine(self._config)

        self._cap = cv2.VideoCapture(self._config.camera.index)
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._config.camera.width)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._config.camera.height)
        self._cap.set(cv2.CAP_PROP_FPS, self._config.camera.fps)

        ok, frame = self._cap.read()
        if not ok or frame is None:
            self._cap.release()
            raise RuntimeError("Unable to read from camera")

        height, width = frame.shape[:2]
        self._painter = Painter((height, width), self._config)

    def run(self) -> None:
        while True:
            ok, frame = self._cap.read()
            if not ok or frame is None:
                break

            # Без отражения, как есть с камеры
            command = self._gesture_engine.process_frame(frame)
            output = self._painter.apply_command(command, frame)

            cv2.imshow("Hand Draw", output)
            key = cv2.waitKey(1) & 0xFF
            if key == 27:
                break

        self._cap.release()
        cv2.destroyAllWindows()
