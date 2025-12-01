# Recognizer module

The recognizer module wraps a sketch classification model from Hugging Face and exposes a small interface suitable for the game and for other callers.

It takes a BGR canvas image, converts it to a normalized RGB sketch image, and runs a classifier model that was fine tuned on the QuickDraw dataset.

## Components

Main pieces:

- `RecognizerConfig` in `config.py`
- `Prediction` and `SketchRecognizer` protocol in `interfaces.py`
- Preprocessing helpers in `preprocessing.py`
- `QuickDrawBeitRecognizer` implementation in `quickdraw_beit.py`

## RecognizerConfig

`RecognizerConfig` describes how the recognizer should be created:

- `model_id: str`  
  Hugging Face model id, by default `"kmewhort/beit-sketch-classifier"`.

- `cache_dir: Path`  
  Local directory for model weights and processor, by default `models/beit-sketch-classifier`.

- `image_size: int`  
  Target square size in pixels for the preprocessed image, by default `224`.

- `labels_path: Path`  
  Optional path to a label file, by default `labels_quickdraw.txt` in the project root.

- `device: str`  
  PyTorch device string, for example `"cpu"`.

`QuickDrawBeitRecognizer` uses this config to initialize the image processor and the model. The `cache_dir` is passed to the Transformers library so all weights stay under `models/`.

## Labels and label source

The recognizer needs a stable list of labels so that the game knows what can be guessed.

`QuickDrawBeitRecognizer` loads labels in this order:

1. If `labels_path` exists, it is read line by line.
   - Expected format per line is either `"index<TAB>label"` or just `"label"`.
   - The file `labels_quickdraw.txt` in the repo can be used for this purpose.

2. If the file is missing or empty, the code falls back to `model.config.id2label` from the Hugging Face model.

3. If there is no `id2label` mapping, labels are generated as `"0"`, `"1"`, and so on up to `num_labels - 1`.

The recognizer exposes a read only sequence of labels via the `labels` property so that the game module can derive its vocabulary.

## Preprocessing

`preprocessing.py` contains two helpers:

- `is_canvas_empty(canvas_bgr: np.ndarray, threshold: int = 5) -> bool`  
  Checks whether the canvas contains any signal above the threshold. This is used by the game to skip classifier calls when nothing has been drawn yet.

- `canvas_to_model_image(canvas_bgr: np.ndarray, size: int) -> PIL.Image`  
  Converts the drawing canvas to an RGB image in a form expected by the classifier. Steps:
  - validate that the input is a BGR image with shape `(H, W, 3)`
  - convert BGR to RGB
  - convert to grayscale using standard luminance weights
  - create a new grayscale image with white background and black strokes:
    - background pixels become white
    - non zero pixels become black
  - resize to `size x size` using bilinear interpolation
  - convert to RGB before passing to the Hugging Face processor

This ensures that the classifier sees a clean sketch with high contrast on a white background.

## SketchRecognizer interface

`interfaces.py` defines a small protocol for sketch recognizers.

`Prediction` dataclass:

- `label: str`
- `score: float` (probability after softmax)

`SketchRecognizer` protocol:

- `labels` property  
  Sequence of all labels known to the recognizer. Used by the game to pick target words and to filter predictions.

- `predict(canvas_bgr: np.ndarray, top_k: int) -> Sequence[Prediction]`  
  Runs the classifier on a BGR canvas and returns top `k` predictions sorted by descending score.

Any custom recognizer implementation should follow this interface.

## QuickDrawBeitRecognizer

`QuickDrawBeitRecognizer` is the concrete implementation used in this project.

Initialization:

- loads `AutoImageProcessor` and `AutoModelForImageClassification` from `config.model_id`
- uses `config.cache_dir` for the Hugging Face cache so all weights stay in `models/`
- moves the model to `config.device`
- loads labels using `_load_labels` as described above

Prediction flow in `predict`:

1. Validate the input `canvas_bgr`.
2. Convert the canvas to an RGB PIL image using `canvas_to_model_image`.
3. Run the image through the processor to get model inputs.
4. Move inputs to the configured device.
5. Call the model in `torch.no_grad()` mode.
6. Apply softmax to obtain probabilities.
7. Take top `k` indices and map them to labels.
8. Return a list of `Prediction` objects.

The recognizer leaves the decision about how many labels to request to the caller. For example, the game module sometimes requests predictions for all labels in order to filter them later.

## Example usage

The recognizer is usually used together with the drawing module. A minimal example:

```python
import cv2
from recognizer import RecognizerConfig, QuickDrawBeitRecognizer

# build recognizer
config = RecognizerConfig()
recognizer = QuickDrawBeitRecognizer(config)

# obtain a canvas as a BGR numpy array
# here we just load an image from disk for the example
canvas = cv2.imread("example_canvas.png")  # shape (H, W, 3), BGR

# run classification
predictions = recognizer.predict(canvas, top_k=5)

for p in predictions:
    print(p.label, p.score)

```

In the actual project the recognizer is owned by the game engine so that the game logic can decide when to call it and how to interpret the results.
