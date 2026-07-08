"""处理流水线：编排 understander + classifier，写回数据库并缓存。"""
from src.db import get_photo, update_result
from src.models.understander import get_understander
from src.models.classifier import get_classifier
from src import config


def process_one(path: str, categories=None, force=False) -> dict:
    """处理单张照片；已处理且非强制时直接返回已有结果。"""
    rec = get_photo(path)
    if rec and rec.get("processed") and not force:
        return rec

    understander = get_understander()
    classifier = get_classifier()

    result = understander.understand(path)
    category = classifier.classify(path, categories or config.DEFAULT_CATEGORIES)
    caption = result["caption"]
    tags = result["tags"]
    # 若 VLM 未给出标签，用类别补充
    if not tags and category and category != "其他":
        tags = [category]

    update_result(path, caption, tags, category)
    return get_photo(path)


def process_photos(paths, categories=None, force=False, progress=None):
    """批量处理；progress(i, total, name) 用于 UI 进度回调。返回处理结果列表。"""
    total = len(paths)
    results = []
    for i, p in enumerate(paths):
        try:
            rec = process_one(p, categories=categories, force=force)
            results.append(rec)
        except Exception as e:
            results.append({"path": p, "error": str(e)})
        if progress:
            progress(i + 1, total, p)
    return results
