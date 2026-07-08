"""统一理解引擎：Qwen2-VL-2B-Instruct（中文 VLM，开放可免登录下载）。

一次推理产出「一句话中文描述」与「中文标签数组」。
本环境无 GPU，使用 CPU + float32 加载；首跑会自动下载权重（约 4–5GB）。
"""
import os
import re
import torch
from PIL import Image

from src import config


class Understander:
    def __init__(self):
        self.model = None
        self.processor = None
        self._vl_utils = None

    def load(self):
        if self.model is not None:
            return
        from transformers import Qwen2VLForConditionalGeneration, Qwen2VLProcessor
        from qwen_vl_utils import process_vision_info

        self._vl_utils = process_vision_info
        # CPU 上用原生 bf16：仅做内存拷贝、无需逐张量转换，物化更快；PyTorch 2.x CPU 支持 bf16。
        dtype = torch.bfloat16 if config.DEVICE == "cpu" else "auto"
        self.model = Qwen2VLForConditionalGeneration.from_pretrained(
            config.UNDERSTANDER_MODEL, torch_dtype=dtype
        )
        self.processor = Qwen2VLProcessor.from_pretrained(config.UNDERSTANDER_MODEL)
        self.model.eval()
        if config.DEVICE == "cpu":
            torch.set_num_threads(max(1, min(8, os.cpu_count() or 4)))

    def understand(self, image_path: str) -> dict:
        """返回 {'caption': str, 'tags': list[str]}。"""
        self.load()
        prompt = (
            "请完成两项任务：\n"
            "1) 用一句简洁、客观的中文描述这张照片的内容；\n"
            "2) 给出 3 到 8 个中文关键词标签，用中文逗号分隔。\n"
            "要求：描述与标签都必须是中文，不要使用英文单词（例如用「山」而非 mountain）。\n"
            "请严格按如下格式输出，不要多余内容：\n"
            "描述：<一句话描述>\n"
            "标签：<标签1>,<标签2>,<标签3>"
        )
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": image_path},
                    {"type": "text", "text": prompt},
                ],
            }
        ]
        text = self.processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        image_inputs, video_inputs = self._vl_utils(messages)
        inputs = self.processor(
            text=[text], images=image_inputs, videos=video_inputs,
            padding=True, return_tensors="pt",
        )
        with torch.no_grad():
            generated = self.model.generate(**inputs, max_new_tokens=160)
        out = generated[0][inputs.input_ids.shape[1]:]
        raw = self.processor.decode(out, skip_special_tokens=True)
        return self._parse(raw)


    @staticmethod
    def _parse(raw: str) -> dict:
        caption, tags = "", []
        cap_match = re.search(r"描述[:：]\s*(.+)", raw)
        if cap_match:
            caption = cap_match.group(1).strip().strip("。. ")
        tag_match = re.search(r"标签[:：]\s*(.+)", raw)
        if tag_match:
            parts = re.split(r"[，,、/]", tag_match.group(1))
            tags = [t.strip().strip("。. ") for t in parts if t.strip()]
            tags = [t for t in tags if t][:8]
        if not caption and raw:
            caption = raw.strip()
        return {"caption": caption, "tags": tags}


_instance = None


def get_understander() -> Understander:
    global _instance
    if _instance is None:
        _instance = Understander()
    return _instance
