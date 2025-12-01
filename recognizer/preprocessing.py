from __future__ import annotations

from typing import Final

import numpy as np
from PIL import Image

_BACKGROUND_VALUE: Final[int] = 255
_STROKE_VALUE: Final[int] = 0


def is_canvas_empty(canvas_bgr: np.ndarray, threshold: int = 5) -> bool:
    """
    Check whether canvas contains any meaningful drawing.

    threshold is applied to the max intensity to filter out tiny noise.
    """
    if canvas_bgr.ndim != 3 or canvas_bgr.shape[2] != 3:
        return True
    max_value = int(canvas_bgr.max())
    return max_value <= threshold


def canvas_to_model_image(canvas_bgr: np.ndarray, size: int) -> Image.Image:
    """
    Convert BGR canvas to an RGB PIL image suitable for BEiT-based classifier.

    Assumes that the canvas is black background with colored strokes.
    Produces a white background with black strokes.
    """
    if canvas_bgr.ndim != 3 or canvas_bgr.shape[2] != 3:
        raise ValueError("canvas_bgr must have shape (H, W, 3)")

    # BGR -> RGB
    rgb = canvas_bgr[..., ::-1]

    # Convert to grayscale
    gray = np.dot(rgb[..., :3], [0.2989, 0.5870, 0.1140]).astype(np.uint8)

    # Black background (0) -> white; non-zero strokes -> black
    mask = gray > 0
    canvas_gray = np.full_like(gray, _BACKGROUND_VALUE, dtype=np.uint8)
    canvas_gray[mask] = _STROKE_VALUE

    pil_gray = Image.fromarray(canvas_gray, mode="L")
    pil_gray = pil_gray.resize((size, size), Image.BILINEAR)

    return pil_gray.convert("RGB")
