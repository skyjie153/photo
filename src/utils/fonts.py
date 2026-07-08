"""定位可用的中文字体，供视频字幕使用。"""
import os
from src import config


def get_cjk_font() -> str:
    """返回系统中文字体路径；若不存在则回退到常见候选。"""
    candidates = [
        config.CJK_FONT,
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
    ]
    for c in candidates:
        if c and os.path.exists(c):
            return c
    return config.CJK_FONT


if __name__ == "__main__":
    print("CJK font:", get_cjk_font())
