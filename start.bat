@echo off
REM 照片智能管家 - Windows 启动脚本
REM 前提：已安装 Python 3.9+ 与 CPU 版 PyTorch（pip install torch --index-url https://download.pytorch.org/whl/cpu）
REM 首次运行会自动下载模型权重（约 3-4GB），请保持联网。
cd /d %~dp0
python start.py
pause
