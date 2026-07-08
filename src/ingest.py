"""图片导入：扫描文件夹、处理上传、生成缩略图并写入数据库。"""
import os
import shutil

from src import config
from src.db import add_photo, get_photo
from src.utils import images


def is_image(path: str) -> bool:
    return path.lower().endswith(config.IMAGE_EXTS)


def scan_folder(folder: str):
    """递归扫描文件夹，返回图片路径列表。"""
    out = []
    for root, _, files in os.walk(folder):
        for f in files:
            if is_image(f):
                out.append(os.path.join(root, f))
    return sorted(out)


def import_paths(paths, progress=None):
    """将路径列表导入数据库并生成缩略图。返回新增数量。"""
    added = 0
    total = len(paths)
    for i, p in enumerate(paths):
        if get_photo(p):
            if progress:
                progress(i + 1, total, os.path.basename(p))
            continue
        w, h = images.get_image_info(p)
        taken = images.get_taken_time(p)
        thumb_rel = os.path.join("thumbs", f"{abs(hash(p))}.jpg")
        thumb_path = os.path.join(config.DATA_DIR, thumb_rel)
        images.make_thumbnail(p, thumb_path)
        add_photo(p, width=w, height=h, taken_at=taken, thumb=thumb_rel if os.path.exists(thumb_path) else "")
        added += 1
        if progress:
            progress(i + 1, total, os.path.basename(p))
    return added


def save_upload(uploaded_file, dest_dir=None):
    """保存上传文件到 samples/uploads，返回保存路径。支持同步文件对象。"""
    dest_dir = dest_dir or os.path.join(config.SAMPLES_DIR, "uploads")
    os.makedirs(dest_dir, exist_ok=True)
    fname = getattr(uploaded_file, "filename", None) or getattr(uploaded_file, "name", "upload.bin")
    dest = os.path.join(dest_dir, os.path.basename(fname))
    data = uploaded_file.read()
    if isinstance(data, str):
        data = data.encode("utf-8")
    with open(dest, "wb") as f:
        f.write(data)
    return dest
