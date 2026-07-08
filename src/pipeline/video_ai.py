"""AI 动态视频（可选增强，云端）。

对每张照片调用云端视频生成 API 产出数秒动态片段；无凭证时返回 None，
由调用方回退到本地静态幻灯片。当前提供可灵(Kling)实现骨架。
"""
import os
import time
import requests

from src import config


def _has_credentials() -> bool:
    if config.DYNAMIC_VIDEO_PROVIDER == "kling":
        return bool(config.KLING_API_KEY)
    if config.DYNAMIC_VIDEO_PROVIDER == "runway":
        return bool(config.RUNWAY_API_KEY)
    return False


def generate_dynamic_clips(image_paths, out_dir=None, duration=4):
    """
    为每张照片生成动态视频片段，返回片段路径列表；不可用时返回 None。
    （需配置对应云端 API Key 环境变量；未配置则回退。）
    """
    if not _has_credentials():
        return None
    out_dir = out_dir or os.path.join(config.OUTPUT_DIR, "dynamic")
    os.makedirs(out_dir, exist_ok=True)
    clips = []
    try:
        if config.DYNAMIC_VIDEO_PROVIDER == "kling":
            clips = _kling(image_paths, out_dir, duration)
        elif config.DYNAMIC_VIDEO_PROVIDER == "runway":
            clips = _runway(image_paths, out_dir, duration)
    except Exception as e:
        print(f"[video_ai] 生成失败，回退静态：{e}")
        return None
    return clips if clips else None


def _kling(image_paths, out_dir, duration):
    """可灵图生视频示例（需 KLING_API_KEY 与对应接口权限）。"""
    api_key = config.KLING_API_KEY
    clips = []
    for i, p in enumerate(image_paths):
        # 此处为调用骨架：实际需按可灵官方 API 上传图片并轮询任务状态。
        # 因依赖外部账号，默认不直接启用；保留结构以便接入。
        raise NotImplementedError("Kling 接入需按官方 API 实现上传与轮询")
    return clips


def _runway(image_paths, out_dir, duration):
    """Runway Gen-2 图生视频示例（需 RUNWAY_API_KEY）。"""
    api_key = config.RUNWAY_API_KEY
    raise NotImplementedError("Runway 接入需按官方 API 实现")
