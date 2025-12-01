# Game module

The game module implements a simple Crocodile style game on top of the drawing and recognizer modules.

It is responsible for:

- picking a target word from the recognizer vocabulary
- showing the word for a short time so the player can remember it
- orchestrating drawing time and periodic guesses
- showing guesses on top of the video feed
- detecting a correct guess and starting a new round

## Components

Main files:

- `config.py` with `GameConfig`
- `state.py` with `GamePhase`, `GameState`, and `GuessOverlayInfo`
- `engine.py` with `CrocodileGameEngine`
- `overlay.py` with `GameOverlayRenderer`
- `app.py` with `CrocodileGameApp` that wires everything together
- `main_game.py` as a thin entry point

## GameConfig

`GameConfig` controls timings, vocabulary size, and basic visuals.

Fields:

- `memorize_duration_ms`  
  How long the target word is shown at the start of a round.

- `guess_interval_ms`  
  How often the game sends the canvas to the recognizer during the drawing phase.

- `show_guess_duration_ms`  
  How long a guess stays on screen in the show guess phase.

- `win_screen_duration_ms`  
  How long the win overlay is shown before starting a new round.

- `max_labels`  
  Optional integer that limits how many labels from the recognizer can be used in the game vocabulary.  
  If `None`, all labels from the recognizer are used.  
  If a positive integer, the game uses the first `max_labels` labels from `recognizer.labels`.

- `win_overlay_alpha`, `win_overlay_color_bgr`  
  Basic style for the win overlay.

- `text_color_bgr`, `text_shadow_color_bgr`  
  Colors for text drawing.

The config is used in both the game engine and the overlay renderer.

## Game state and phases

`state.py` defines the game phases and the state container.

`GamePhase`:

- `MEMORIZE_TARGET`  
  Target word is visible, drawing is blocked.

- `DRAWING`  
  Player can draw and the game periodically calls the recognizer.

- `SHOW_GUESS`  
  The latest guess is shown for a short time.

- `WIN`  
  Player has won, a green overlay is shown.

`GameState`:

- `target_label: str`  
  Current target word that was picked for this round.

- `used_guesses: set[str]`  
  Words that have already been shown as guesses in this round. The game will not repeat them.

- `phase: GamePhase`  
  Current phase.

- `phase_started_ms: int`  
  Timestamp of when the current phase started.

- `next_inference_ms: int`  
  Timestamp of when the next recognizer call should happen during the drawing phase.

- `current_guess: Optional[str]`  
  Latest guess that is being shown in the show guess phase.

- `last_guess_correct: bool`  
  Whether the last guess matched the target.

`GuessOverlayInfo` is a data structure returned by the engine to describe what should be drawn on top of the frame:

- `phase: GamePhase`
- `target_label`, `target_ms_left`
- `guess_label`, `guess_ms_left`
- `win_label`
- `should_clear_canvas`

The overlay renderer uses this object to decide what to draw. The app uses `should_clear_canvas` to reset the drawing canvas when a new round starts or when the memorize phase ends.

## CrocodileGameEngine

`CrocodileGameEngine` owns the game state and uses a `SketchRecognizer` instance to make guesses.

Initialization:

- reads `recognizer.labels` to obtain the full list of labels
- applies `GameConfig.max_labels` if it is set:
  - if `max_labels` is not `None` and positive, the vocabulary list is truncated to the first `max_labels` entries
- stores this list as `_labels` and a corresponding set `_allowed_labels`
- internal state is stored in a `GameState` instance

Public methods:

- `start_new_round(now_ms: int) -> None`  
  Picks a random target from `_labels`, resets game state, and enters `MEMORIZE_TARGET` phase.  
  Sets `phase_started_ms` and schedules the first inference time.

- `update(now_ms: int, canvas_bgr: np.ndarray) -> GuessOverlayInfo`  
  Main update method called once per frame from the app.  
  It inspects the current phase, updates timers, and optionally calls the recognizer.  
  Returns `GuessOverlayInfo` to describe the overlay and whether the canvas should be cleared.

Phase behaviour:

- `MEMORIZE_TARGET`  
  - computes remaining time  
  - when time runs out:
    - switches to `DRAWING`
    - clears used guesses
    - schedules the next inference time
    - asks the app to clear the canvas through `should_clear_canvas`

- `DRAWING`  
  - if the current time is past `next_inference_ms` and the canvas is not empty:
    - calls `_infer_next_guess(canvas_bgr)`
    - if a new label is returned:
      - stores it as `current_guess`
      - adds it to `used_guesses`
      - if it equals `target_label`, enters `WIN`
      - otherwise enters `SHOW_GUESS`
    - schedules the next inference time by adding `guess_interval_ms`
  - returns overlay info for the drawing phase (no additional text by default)

- `SHOW_GUESS`  
  - keeps showing `current_guess` until `show_guess_duration_ms` has passed
  - then returns to `DRAWING`

- `WIN`  
  - shows the win overlay for `win_screen_duration_ms`
  - then starts a new round and returns overlay info for the initial memorize phase of the next round

Inference helper `_infer_next_guess`:

- determines how many labels the recognizer knows
- requests predictions for all labels using `predict(canvas_bgr, top_k=total_labels)`
- iterates predictions in descending order of score
- returns the first label that:
  - belongs to `_allowed_labels`
  - is not in `used_guesses`
- returns `None` if no such label exists

This ensures that:

- the game never guesses labels that are outside its vocabulary
- each label is used at most once per round

## GameOverlayRenderer

`GameOverlayRenderer` consumes `GuessOverlayInfo` and draws overlays on top of a BGR frame using OpenCV.

Behaviour by phase:

- `MEMORIZE_TARGET`  
  - draws the target word centered near the top of the frame  
  - if `target_ms_left` is provided, shows a small countdown in seconds

- `SHOW_GUESS`  
  - draws `<guess_label>?` centered near the top

- `WIN`  
  - draws a full screen semi transparent rectangle in `win_overlay_color_bgr`  
  - overlays the word `WIN!` and the winning label

Text is drawn with a simple shadow for legibility using `text_shadow_color_bgr` behind `text_color_bgr`.

## CrocodileGameApp and main_game.py

`CrocodileGameApp` owns all runtime objects needed to run the game:

- camera capture using `APP_CONFIG.camera`
- `GestureEngine` from the drawing module
- `Painter` for the drawing canvas
- `QuickDrawBeitRecognizer` from the recognizer module
- `CrocodileGameEngine` with a `GameConfig` instance
- `GameOverlayRenderer`

Main loop:

1. Read a frame from the camera.
2. Run `GestureEngine.process_frame` to get a drawing command.
3. Block drawing during `MEMORIZE_TARGET` by replacing the command with `NONE` in that phase. In all other phases the player can keep drawing.
4. Pass the effective command to `Painter.apply_command` to get `frame_with_drawing`.
5. Obtain the current canvas with `Painter.get_canvas`.
6. Call `CrocodileGameEngine.update(now_ms, canvas)` to advance the game.
7. If `GuessOverlayInfo.should_clear_canvas` is `True`, call `Painter.clear_canvas`.
8. Pass `frame_with_drawing` and `GuessOverlayInfo` to `GameOverlayRenderer.apply`.
9. Show the final frame in a window.
10. Exit on `ESC`.

`main_game.py` is a thin entry point:

```python
from game import CrocodileGameApp


def main() -> None:
    app = CrocodileGameApp()
    app.run()


if __name__ == "__main__":
    main()
```

This mirrors the pattern used for the standalone drawing app.

## Tuning the game

To adjust the game behaviour:

- edit `GameConfig` in `game/config.py`:
  - decrease `memorize_duration_ms` if you want a faster game
  - adjust `guess_interval_ms` to control how often the model is called
  - tune `show_guess_duration_ms` and `win_screen_duration_ms` for user experience
  - set `max_labels` to a small number while testing, then increase it when you are happy with the flow

To control which labels are used, you can:

- adjust the order or content of `labels_quickdraw.txt`
- set `max_labels` so only the first N labels from this file are used

The game logic and recognizer are decoupled, so you can plug in a different recognizer implementation as long as it follows the `SketchRecognizer` protocol.
