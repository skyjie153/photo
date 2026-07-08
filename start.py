"""
一键启动：运行 FastAPI 后端并打开前端页面。
后端地址 http://127.0.0.1:8000 ，前端页面会在浏览器自动打开；
也可直接双击 web/index.html（需后端已运行）。

注意（Windows 7）：
  - 需安装 Python 3.9+ 与 CPU 版 PyTorch。
  - 首次处理会下载模型权重（约 3–4GB），请保持联网。
  - 若双击 index.html 无反应，请确认本脚本已运行、且防火墙允许 8000 端口。
"""
import os
import sys
import time
import threading
import webbrowser


def main():
    import uvicorn
    # 确保当前目录在 sys.path，便于 import src / server
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

    url = "http://127.0.0.1:8000/"

    def open_browser():
        time.sleep(2.5)
        try:
            webbrowser.open(url)
        except Exception:
            pass

    threading.Thread(target=open_browser, daemon=True).start()
    print("照片智能管家 启动中 →", url)
    print("（按 Ctrl+C 停止）")
    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=False)


if __name__ == "__main__":
    main()
