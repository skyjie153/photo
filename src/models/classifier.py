"""分类器：Chinese-CLIP 零样本，将照片归入用户自定义类别。

轻量、CPU 友好；与 VLM 的标签/描述互补。无候选匹配时归为「其他」。
"""
import torch
from PIL import Image

from src import config


class Classifier:
    def __init__(self):
        self.model = None
        self.processor = None

    def load(self):
        if self.model is not None:
            return
        from transformers import ChineseCLIPProcessor, ChineseCLIPModel

        self.model = ChineseCLIPModel.from_pretrained(config.CLASSIFIER_MODEL)
        self.processor = ChineseCLIPProcessor.from_pretrained(config.CLASSIFIER_MODEL)
        self.model.eval()

    def classify(self, image_path: str, categories=None) -> str:
        self.load()
        categories = categories or config.DEFAULT_CATEGORIES
        # 确保有「其他」兜底类别
        if "其他" not in categories:
            categories = list(categories) + ["其他"]
        image = Image.open(image_path).convert("RGB")
        inputs = self.processor(
            text=categories, images=image, return_tensors="pt", padding=True
        )
        with torch.no_grad():
            out = self.model(**inputs)
        probs = out.logits_per_image.softmax(dim=1)[0]
        best_idx = int(probs.argmax())
        best_cat = categories[best_idx]
        best_prob = float(probs[best_idx])
        if best_prob < config.CLASSIFY_THRESHOLD and "其他" in categories:
            return "其他"
        return best_cat


_instance = None


def get_classifier() -> Classifier:
    global _instance
    if _instance is None:
        _instance = Classifier()
    return _instance
