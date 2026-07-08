"""本地视频合成：幻灯片 + 转场 + 中文字幕 + 背景音乐 -> MP4。

使用 moviepy 构建画面（含字幕），再用 ffmpeg 混入背景音乐。
"""
import os
import subprocess

from moviepy import ImageClip, TextClip, CompositeVideoClip, vfx
from src import config
from src.utils.fonts import get_cjk_font


def _build_clip(rec, resolution, duration, transition, transition_duration, burn_subtitle, font_size):
    img = ImageClip(rec["path"]).resized(resolution).with_duration(duration)
    clip = img
    font = get_cjk_font()
    if burn_subtitle and rec.get("caption") and font:
        txt = (
            TextClip(
                text=rec["caption"],
                font=font,
                font_size=font_size,
                color="white",
                stroke_color="black",
                stroke_width=2,
            )
            .with_duration(duration)
            .with_position(("center", "bottom"))
        )
        clip = CompositeVideoClip([img, txt])
    return clip


def build_video(photos, out_path, params=None):
    """
    photos: list of dict(path, caption)
    params: dict 见 config.VIDEO_DEFAULTS
    返回 out_path（成功）或抛出异常。
    """
    params = {**config.VIDEO_DEFAULTS, **(params or {})}
    resolution = tuple(params["resolution"])
    duration = float(params["duration_per_photo"])
    td = float(params["transition_duration"])
    transition = params["transition"]
    burn_subtitle = params["burn_subtitle"]
    font_size = int(params["font_size"])
    fps = int(params["fps"])

    if not photos:
        raise ValueError("没有可生成的照片")

    base_clips = [
        _build_clip(r, resolution, duration, transition, td, burn_subtitle, font_size)
        for r in photos
    ]

    layers = []
    t = 0.0
    for i, clip in enumerate(base_clips):
        c = clip.with_start(t)
        if i > 0 and transition in ("crossfade", "fade") and td > 0:
            c = c.with_effects([vfx.CrossFadeIn(td)])
        layers.append(c)
        t += duration - (td if i > 0 and transition in ("crossfade", "fade") and td > 0 else 0)

    final = CompositeVideoClip(layers, size=resolution).with_duration(max(t, duration))
    final.write_videofile(out_path, fps=fps, codec="libx264", audio=False)

    # 混入背景音乐
    bgm = params.get("bgm_path")
    vol = float(params.get("bgm_volume", 0.4))
    if bgm and os.path.exists(bgm):
        tmp = out_path + ".tmp.mp4"
        cmd = [
            "ffmpeg", "-y", "-i", out_path, "-stream_loop", "-1", "-i", bgm,
            "-filter_complex", f"[1:a]volume={vol}[a]",
            "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
            "-shortest", "-pix_fmt", "yuv420p", tmp,
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.replace(tmp, out_path)

    return out_path
