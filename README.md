# Hand Draw Crocodile

![Python](https://img.shields.io/badge/python-3.11%2B-blue) ![License](https://img.shields.io/badge/license-MIT-green.svg)

Gesture based drawing and a simple Crocodile style guessing game on top of a webcam stream.

The project has three main modules:

- Drawing module: webcam capture, gesture recognition, and a virtual brush canvas.
- Recognizer module: sketch classifier on top of a Hugging Face model trained on QuickDraw.
- Game module: Crocodile style game loop that picks a word, shows it for a short time, and then tries to guess your drawing.

You can run the drawing app on its own or start the full game.

## Features

- Gesture based drawing on top of a live camera feed.
- MediaPipe gesture recognizer for hand landmarks and gesture labels.
- Sketch classification with a BEiT model fine tuned on QuickDraw classes.
- Crocodile style game:
  - the app shows a target word for a few seconds
  - you draw the word in the air using your hand
  - the model periodically guesses what you drew
  - if the guess matches the target you get a win screen and a new round

## Install

Requirements:

- Python 3.11 or newer
- Windows, macOS, or Linux
- A webcam visible to OpenCV
- Internet access on the first run so the sketch classification model can be downloaded

Clone the repo and create a virtual environment.

### Windows (PowerShell)

```powershell
git clone https://github.com/Romanafanasyev/hand-draw-crocodile.git
cd hand-draw-crocodile
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Windows (cmd.exe)

```cmd
git clone https://github.com/Romanafanasyev/hand-draw-crocodile.git
cd hand-draw-crocodile
python -m venv .venv
.\.venv\Scripts\activate.bat
pip install -r requirements.txt
```

### Linux or macOS (bash or zsh)

```bash
git clone https://github.com/Romanafanasyev/hand-draw-crocodile.git
cd hand-draw-crocodile
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Gesture recognizer model

The hand gesture recognizer model is not stored in the repository. It is a MediaPipe gesture recognizer model downloaded from:

https://ai.google.dev/edge/mediapipe/solutions/vision/gesture_recognizer

To run the drawing module and the game you need to place the model file under `models/`:

1. Download a gesture recognizer `.task` file from the link above.
2. Create the `models/` directory in the repo root if it does not exist.
3. Save the file as:

   ```text
   models/gesture_recognizer.task
   ```

4. `models/gesture_recognizer.task` is listed in `.gitignore` so git will not try to commit the model.

The drawing module config points to `models/gesture_recognizer.task` by default. See `drawing module` documentation for more detail.

## QuickDraw sketch classifier model

The sketch classifier uses a Hugging Face model:

- Model id: `kmewhort/beit-sketch-classifier`
- Default cache directory: `models/beit-sketch-classifier`

On the first run the Transformers library will download the model weights and the processor into `models/beit-sketch-classifier`.  
The `models/` directory is git ignored so weights are not committed.

For more detail about preprocessing and the recognizer interface see the `recognizer module` documentation.

## Quickstart

Activate your virtual environment and run one of the entry points.

### Drawing only

```bash
python main.py
```

This starts a window with a live camera feed and gesture based drawing.  
You can switch colors with horizontal palm swipes, clear the canvas with two open palms or a victory gesture, and draw with the tip of your index finger.

### Crocodile game

```bash
python main_game.py
```

The game flow:

1. The app shows a target word for a few seconds so you can remember it.
2. The word disappears and you can draw. You can keep drawing while the game is trying to guess.
3. Every few seconds the current canvas is sent to the sketch recognizer.
4. The game picks the most probable word that belongs to the current game vocabulary and has not been used in this round.
5. The guess is shown on top of the video feed for a short time. If it matches the target word you get a green win overlay and a new round starts.

The vocabulary size for each round and the timing values are configurable in `game/config.py`.

## Project layout

Simplified layout:

```text
hand-draw/
  README.md

  main.py                 entry point for drawing only
  main_game.py            entry point for the Crocodile game

  drawing/ or app/        drawing module: camera, gestures, painter
  recognizer/             sketch recognizer module
  game/                   game loop and overlays

  models/                 model weights (git ignored)
    gesture_recognizer.task
    beit-sketch-classifier/...

  labels_quickdraw.txt    label list for QuickDraw classes

  docs/
    DRAWING_MODULE.md
    RECOGNIZER_MODULE.md
    GAME_MODULE.md
```

## Documentation

Module specific documentation lives under `docs/`:

- `docs/DRAWING_MODULE.md` describes the drawing module: camera loop, gesture engine, painter, and configuration.
- `docs/RECOGNIZER_MODULE.md` describes the sketch recognizer: preprocessing, interfaces, and the BEiT based implementation.
- `docs/GAME_MODULE.md` describes the game module: phases, state machine, overlays, and the Crocodile game app wrapper.

This README stays in the project root as an overview and quickstart guide.

## License

MIT. See LICENSE.
