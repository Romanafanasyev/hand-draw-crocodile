from __future__ import annotations

from pathlib import Path
from typing import List, Sequence

import numpy as np
import torch
from transformers import AutoImageProcessor, AutoModelForImageClassification

from .config import RecognizerConfig
from .interfaces import Prediction, SketchRecognizer
from .preprocessing import canvas_to_model_image


class QuickDrawBeitRecognizer(SketchRecognizer):
    def __init__(self, config: RecognizerConfig) -> None:
        self._config = config
        self._device = torch.device(config.device)

        self._processor = AutoImageProcessor.from_pretrained(
            config.model_id,
            cache_dir=str(config.cache_dir),
        )
        self._model = AutoModelForImageClassification.from_pretrained(
            config.model_id,
            cache_dir=str(config.cache_dir),
        ).to(self._device)
        self._model.eval()

        self._labels = self._load_labels(config.labels_path, self._model)

    @property
    def labels(self) -> Sequence[str]:
        return self._labels

    def predict(self, canvas_bgr: np.ndarray, top_k: int) -> Sequence[Prediction]:
        if canvas_bgr.ndim != 3 or canvas_bgr.shape[2] != 3:
            raise ValueError("canvas_bgr must have shape (H, W, 3)")

        image = canvas_to_model_image(canvas_bgr, self._config.image_size)

        inputs = self._processor(images=image, return_tensors="pt")
        inputs = {k: v.to(self._device) for k, v in inputs.items()}

        with torch.no_grad():
            outputs = self._model(**inputs)
            logits = outputs.logits[0]
            probs = torch.nn.functional.softmax(logits, dim=-1)

        k = int(min(max(top_k, 1), probs.shape[0]))
        top_probs, top_indices = torch.topk(probs, k)

        predictions: List[Prediction] = []
        for score, idx in zip(top_probs.tolist(), top_indices.tolist()):
            label = self._labels[idx] if idx < len(self._labels) else str(idx)
            predictions.append(Prediction(label=label, score=float(score)))

        return predictions

    @staticmethod
    def _load_labels(labels_path: Path, model) -> List[str]:
        """
        Load labels from file if available, otherwise from model config.
        Expected file format: "<index>\\t<label>" per line.
        """
        if labels_path.is_file():
            lines = labels_path.read_text(encoding="utf-8").splitlines()
            indexed_labels: List[str] = []
            for line in lines:
                if not line.strip():
                    continue
                parts = line.split("\t", maxsplit=1)
                if len(parts) == 2:
                    _, label = parts
                else:
                    label = parts[0]
                indexed_labels.append(label)
            if indexed_labels:
                return indexed_labels

        id2label = model.config.id2label
        if isinstance(id2label, dict) and id2label:
            keys = sorted(id2label.keys(), key=lambda x: int(x) if str(x).isdigit() else x)
            return [id2label[k] for k in keys]

        num_labels = int(getattr(model.config, "num_labels", 0) or 0)
        return [str(i) for i in range(num_labels)]
