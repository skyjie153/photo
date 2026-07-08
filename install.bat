@echo off
chcp 65001 >nul
title 照片智能管家 - 一键安装依赖（Windows 7 适用）
cd /d %~dp0

echo ============================================================
echo    照片智能管家 - 依赖一键安装（Windows 7 / 10 / 11 通用）
echo ============================================================
echo.

REM ------------------------------------------------------------
REM 1) 检测 Python
REM ------------------------------------------------------------
where python >nul 2>nul
if errorlevel 1 (
    echo [错误] 未检测到 Python。
    echo   请先到 https://www.python.org/downloads/windows/ 安装 Python 3.9+，
    echo   安装时务必勾选 “Add Python to PATH”。
    pause
    exit /b 1
)

REM ------------------------------------------------------------
REM 2) 检查版本 >= 3.9
REM ------------------------------------------------------------
python -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)" 2>nul
if errorlevel 1 (
    echo [错误] 需要 Python 3.9 或更高版本，当前版本为：
    python --version
    pause
    exit /b 1
)
echo [OK] 检测到 Python：
python --version
echo.

REM ------------------------------------------------------------
REM 3) 升级 pip
REM ------------------------------------------------------------
echo [*] 升级 pip ...
python -m pip install --upgrade pip
echo.

REM ------------------------------------------------------------
REM 4) 安装 CPU 版 PyTorch（官方源，体积较大，请耐心等待）
REM ------------------------------------------------------------
echo [1/2] 安装 CPU 版 PyTorch（可能需数分钟）...
python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
if errorlevel 1 (
    echo.
    echo [警告] 最新 PyTorch 安装失败（Windows 7 可能因缺少运行库而不支持新版）。
    echo   请尝试改用兼容 Win7 的旧版本（复制下面整行执行）：
    echo   python -m pip install torch==1.13.1+cpu torchvision==0.14.1+cpu --index-url https://download.pytorch.org/whl/cpu
    echo.
)
echo.

REM ------------------------------------------------------------
REM 5) 安装其余依赖
REM ------------------------------------------------------------
echo [2/2] 安装其余依赖（fastapi / transformers / moviepy 等）...
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo [错误] 依赖安装出现错误，请检查网络后重试。
    pause
    exit /b 1
)
echo.

REM ------------------------------------------------------------
REM 6) 准备中文字体（视频字幕需要，失败不影响主程序）
REM ------------------------------------------------------------
call :ensure_font
echo.

echo ============================================================
echo   安装完成！
echo   接下来双击 start.bat 即可启动“照片智能管家”。
echo   （首次使用会联网下载模型权重，约 3-4GB，请耐心等待）
echo ============================================================
pause
exit /b 0


:ensure_font
set "FD=assets\fonts"
if not exist "%FD%" mkdir "%FD%"

REM 优先使用 Windows 自带的中文字体（中文版 Win7 自带微软雅黑）
if exist "%SystemRoot%\Fonts\msyh.ttc" (
    echo [OK] 检测到系统微软雅黑字体，视频字幕可使用。
    goto :eof
)
if exist "%SystemRoot%\Fonts\simhei.ttf" (
    echo [OK] 检测到系统黑体（SimHei），视频字幕可使用。
    goto :eof
)

REM 否则尝试把 Noto Sans SC 下载到项目内（非致命）
if exist "%FD%\NotoSansSC-Regular.otf" (
    echo [OK] 已存在项目内中文字体。
    goto :eof
)

echo [*] 未检测到系统中文，正在尝试下载 Noto Sans SC（用于视频字幕，可跳过）...
powershell -Command "try { Invoke-WebRequest -Uri 'https://github.com/notofonts/noto-cjk/raw/main/Sans/SubsetOTF/SC/NotoSansSC-Regular.otf' -OutFile 'assets\fonts\NotoSansSC-Regular.otf' -ErrorAction Stop } catch { exit 1 }" 2>nul
if exist "%FD%\NotoSansSC-Regular.otf" (
    echo [OK] 中文字体已下载就绪。
) else (
    echo [警告] 字体下载失败（不影响主程序，仅视频无字幕）。
    echo   如需中文视频字幕，可手动把一个 .ttf/.otf 中文字体放到： %FD%\
)
goto :eof
