"""图像处理工具：缩略图、尺寸、EXIF 拍摄时间。"""
import os
from datetime import datetime
from PIL import Image

from src import config

# EXIF 标签 ID（数值，避免依赖 Pillow 版本差异）
TAG_DATETIME_ORIGINAL = 36867  # 0x9003
TAG_DATETIME = 306             # 0x0132


def get_image_info(path: str):
    """返回 (width, height)。"""
    try:
        with Image.open(path) as im:
            return im.width, im.height
    except Exception:
        return None, None


def get_taken_time(path: str):
    """返回 ISO 格式拍摄时间（EXIF 优先，否则文件修改时间）。无则返回 None。"""
    try:
        with Image.open(path) as im:
            exif = im._getexif()
            if exif:
                for tag in (TAG_DATETIME_ORIGINAL, TAG_DATETIME):
                    if tag in exif and exif[tag]:
                        try:
                            return datetime.strptime(exif[tag], "%Y:%m:%d %H:%M:%S").isoformat()
                        except ValueError:
                            continue
    except Exception:
        pass
    try:
        mtime = os.path.getmtime(path)
        return datetime.fromtimestamp(mtime).isoformat()
    except Exception:
        return None


def make_thumbnail(src: str, dst: str, size=config.THUMB_SIZE) -> str:
    """生成缩略图并保存，返回 dst。失败返回空字符串。"""
    try:
        with Image.open(src) as im:
            im = im.convert("RGB")
            im.thumbnail(size, Image.LANCZOS)
            im.save(dst, "JPEG", quality=85)
        return dst
    except Exception as e:
        print(f"[thumbnail] 失败 {src}: {e}")
        return ""


def load_rgb(path: str):
    """以 RGB 模式打开图片，供模型推理使用。"""
    return Image.open(path).convert("RGB")
