# Drawing module

The drawing module is responsible for webcam capture, hand gesture recognition, and the virtual brush canvas.  
It can be used on its own as a standalone drawing app, and it is also used as a building block in the Crocodile game.


## Components

Main components:

- `AppConfig` and related dataclasses in `config.py`
- `GestureEngine` in `gestures.py`
- `Painter` in `painter.py`
- `HandDrawApp` in `app.py`
- `main.py` as a thin entry point

### Configuration

`config.py` defines immutable dataclasses that describe how the drawing module behaves.

Key pieces:

- `CameraConfig`  
  - `index` camera index for OpenCV  
  - `width`, `height` frame size  
  - `fps` target frames per second

- `GestureModelConfig`  
  - `model_path` path to the MediaPipe `gesture_recognizer.task` file  
  - `min_score` minimum confidence for gesture recognition  
  - `max_hands` maximum number of hands to track

- `BrushConfig`  
  - `colors` list of BGR colors for the brush  
  - `thickness_min` and `thickness_max`  
  - `thickness_smoothing` smoothing factor when adapting brush thickness

- `GestureTuningConfig`  
  - `swipe_distance_threshold` normalized horizontal distance used to detect a swipe  
  - `swipe_cooldown_ms` cooldown between swipe detections  
  - `clear_hold_ms` how long two open palms must be visible before clearing the canvas

- `AppVisualConfig`  
  - `background_alpha` originally controlled blending, currently drawing is composited directly

`APP_CONFIG` is a single global instance of `AppConfig` used by both the standalone app and the game wrapper.

You can tune the drawing behaviour by editing these dataclasses.

## Gesture recognizer model

The drawing module uses MediaPipe Tasks gesture recognizer. The model file is expected at:

```text
models/gesture_recognizer.task
```

The file is not committed to the repository and is listed in `.gitignore`.

To obtain the model:

1. Open the MediaPipe gesture recognizer page:  
   https://ai.google.dev/edge/mediapipe/solutions/vision/gesture_recognizer
2. Download a gesture recognizer model in `.task` format.
3. Create the `models/` directory in the project root if it does not exist.
4. Place the file under `models/gesture_recognizer.task`.

The `GestureModelConfig.model_path` field points to this location by default.

## Gesture engine

`GestureEngine` wraps the MediaPipe gesture recognizer and translates its output into drawing commands.

Public API:

- `process_frame(frame_bgr: np.ndarray) -> ToolCommand`

`ToolCommand` is a simple dataclass:

- `type: CommandType`
- `point: Optional[tuple[int, int]]`
- `brush_thickness: Optional[float]`

`CommandType` enumerates possible actions:

- `NONE`  
- `DRAW`  
- `CLEAR_CANVAS`  
- `NEXT_COLOR`  
- `PREV_COLOR`

`GestureEngine` applies the following logic:

- If no hands are detected, internal swipe and clear state is reset and `NONE` is returned.
- Two open palms held for `clear_hold_ms` lead to `CLEAR_CANVAS`.
- A single open palm moving horizontally can trigger `NEXT_COLOR` or `PREV_COLOR` depending on swipe direction.
- A single Victory gesture triggers a clear as well.
- If none of the clear or swipe gestures are active, the engine chooses one primary hand and computes a `DRAW` command based on the index fingertip position.

Finger geometry heuristics are used to detect a closed fist, in which case drawing is disabled.

The engine keeps a frame timestamp in milliseconds to feed MediaPipe `recognize_for_video`.

## Painter

`Painter` owns an off screen BGR canvas and maintains drawing state:

- current canvas image
- last drawing point
- current brush thickness
- current color index

Key methods:

- `apply_command(command: ToolCommand, frame_bgr: np.ndarray) -> np.ndarray`  
  Applies the command, updates the canvas, and overlays it on top of the camera frame.

- `get_canvas() -> np.ndarray`  
  Returns a copy of the current canvas without the camera image.

- `clear_canvas() -> None`  
  Clears the canvas and resets the last point.

Drawing behaviour:

- If the command type is not `DRAW`, stroke continuity is reset, so separate strokes do not connect accidentally.
- `CLEAR_CANVAS` clears the canvas.
- `NEXT_COLOR` and `PREV_COLOR` update the brush color index in a circular way.
- `DRAW` draws an anti aliased line between the last point and the new point, with smoothed thickness.
- The canvas is then copied over the camera frame using a boolean mask, so drawn pixels replace the underlying video pixels.

`_draw_ui` renders a small color swatch rectangle in the top left corner to indicate the active brush color.

## HandDrawApp

`HandDrawApp` is a small wrapper that wires components together:

- opens a camera with settings from `AppConfig`
- creates a `GestureEngine` and a `Painter`
- in the main loop:
  - reads a frame from the camera
  - runs `GestureEngine.process_frame`
  - feeds the resulting command to `Painter.apply_command`
  - shows the result in a window called `Hand Draw`
  - exits on `ESC`

`main.py` is the entry point that constructs `HandDrawApp` and calls `run()`.

## Using the drawing module on its own

To run the drawing module without the game:

```bash
python main.py
```

Before running:

- make sure `models/gesture_recognizer.task` exists
- adjust camera and gesture configuration in `config.py` if needed

The drawing module is also used by the game wrapper. The game calls:

- `GestureEngine.process_frame` to get drawing commands
- `Painter.apply_command` to build the composed frame
- `Painter.get_canvas` to pass the pure canvas to the sketch recognizer
- `Painter.clear_canvas` when starting a new round
