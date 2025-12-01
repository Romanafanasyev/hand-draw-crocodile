from pathlib import Path

import numpy as np
import torch
from PIL import Image
from transformers import AutoImageProcessor, AutoModelForImageClassification

MODEL_ID = "kmewhort/beit-sketch-classifier"
MODEL_CACHE_DIR = Path("models") / "beit-sketch-classifier"
IMAGE_PATH = Path("Untitled.jfif")  # твой кот
TOP_K = 5


def load_model_and_processor():
    print(f"Загружаю {MODEL_ID}")
    processor = AutoImageProcessor.from_pretrained(
        MODEL_ID,
        cache_dir=MODEL_CACHE_DIR,
    )
    model = AutoModelForImageClassification.from_pretrained(
        MODEL_ID,
        cache_dir=MODEL_CACHE_DIR,
    )
    model.eval()
    return processor, model


def load_image_for_beit(path: Path) -> Image.Image:
    if not path.exists():
        raise FileNotFoundError(f"Картинка не найдена: {path}")

    print(f"Открываю картинку: {path}")
    img = Image.open(path).convert("L")  # ч/б

    # Приводим к формату, близкому к тому, что в model card:
    # 224x224, белый фон, чёрные линии, затем в RGB
    img = img.resize((224, 224), resample=Image.BILINEAR)

    # Нормализуем фон: бинаризуем слегка, чтобы получить более «чистые» линии
    arr = np.array(img)
    # простой трешхолд, если фон серый
    arr = np.where(arr > 240, 255, arr)  # можно поиграться
    img = Image.fromarray(arr.astype("uint8")).convert("RGB")

    return img


def main():
    MODEL_CACHE_DIR.mkdir(parents=True, exist_ok=True)

    processor, model = load_model_and_processor()
    image = load_image_for_beit(IMAGE_PATH)

    inputs = processor(images=image, return_tensors="pt")

    with torch.no_grad():
        outputs = model(**inputs)
        probs = outputs.logits.softmax(dim=-1)

    id2label = model.config.id2label

    topk = torch.topk(probs, k=TOP_K)
    top_probs = topk.values[0].tolist()
    top_indices = topk.indices[0].tolist()

    print(f"\nТоп-{TOP_K} предсказаний:")
    for rank, (idx, p) in enumerate(zip(top_indices, top_probs), start=1):
        label = id2label[int(idx)]
        print(f"{rank:>2}. {label:30s} p={p:.3f}")


if __name__ == "__main__":
    main()
