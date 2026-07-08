"""定位可用的中文字体，供视频字幕使用。

跨平台兼容：
  - Windows：优先使用系统自带微软雅黑 / 黑体，其次项目内 assets/fonts 自带字体
  - Linux  ：沿用系统 Noto Sans CJK
  - 全部缺失时返回 None（调用方应优雅跳过字幕，而非崩溃）
"""
import os
import sys

from src import config


def get_cjk_font() -> str | None:
    """返回系统中文字体路径；若都不存在则返回 None。"""
    candidates: list[str] = []

    # 项目内自带字体（install.bat 会尝试下载到这里）
    candidates.append(os.path.join(config.ASSETS_DIR, "fonts", "NotoSansSC-Regular.otf"))
    candidates.append(os.path.join(config.ASSETS_DIR, "fonts", "NotoSansSC-Regular.ttf"))

    # 原配置中的字体（多为 Linux 路径）
    candidates.append(config.CJK_FONT)

    if sys.platform.startswith("win"):
        win = os.environ.get("SystemRoot", "C:\\Windows")
        candidates += [
            os.path.join(win, "Fonts", "msyh.ttc"),       # 微软雅黑（中文版 Win7+ 自带）
            os.path.join(win, "Fonts", "msyh.ttf"),
            os.path.join(win, "Fonts", "simhei.ttf"),     # 黑体
            os.path.join(win, "Fonts", "simsun.ttc"),     # 宋体
            os.path.join(win, "Fonts", "simsun.ttf"),
        ]
    else:
        candidates += [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
            "/System/Library/Fonts/PingFang.ttc",          # macOS
        ]

    for c in candidates:
        if c and os.path.exists(c):
            return c
    return None


if __name__ == "__main__":
    print("CJK font:", get_cjk_font())
