# 照片智能管家（本地 / 离线）

一个**完全在本机运行、不依赖任何云端 API** 的照片管理工具：

- 🗂 **自动分类**：用 Chinese-CLIP 零样本分类（人物 / 风景 / 美食 / 宠物 / 建筑 / 植物 / 动物 / 文档 / 运动 / 夜景 / 其他）
- 🏷 **内容标签**：用 Qwen2-VL 视觉语言模型识别画面内容，生成中文标签
- 📝 **一句话描述**：每张照片自动生成一句中文描述
- 🎬 **生成视频**：把一组照片合成为幻灯片视频（转场 + 中文字幕 + 背景音乐），可选云端 AI 动态视频（无密钥时自动回退为静态）

> 所有推理均在本地 CPU 完成，照片**不会离开你的电脑**。

---

## 一、Windows 7 一键安装（推荐）

1. 安装 **Python 3.9+**（官网下载，安装时务必勾选 **Add Python to PATH**）。
2. 双击项目里的 **`install.bat`**，它会自动：
   - 检查 Python 版本
   - 升级 pip
   - 安装 **CPU 版 PyTorch**（官方源）
   - 安装其余依赖（`requirements.txt`）
   - 准备中文字体（用于视频字幕）
3. 安装完成后双击 **`start.bat`** 启动；浏览器会自动打开 `http://127.0.0.1:8000`。

> ⚠️ **Windows 7 注意事项**
> - 最新版 PyTorch 的 Windows wheel 可能要求 Windows 10+。若 `install.bat` 装 PyTorch 失败，请改用兼容 Win7 的旧版本（在命令行执行）：
>   ```bat
>   python -m pip install torch==1.13.1+cpu torchvision==0.14.1+cpu --index-url https://download.pytorch.org/whl/cpu
>   python -m pip install -r requirements.txt
>   ```
> - 首次处理照片会联网下载模型权重（约 3–4GB），请保持网络畅通。
> - 若双击 `web/index.html` 打不开图库，请确认 `start.bat` 已运行、且防火墙允许 8000 端口。

---

## 二、Linux / macOS

```bash
python3 -m pip install -r requirements.txt
python3 start.py          # 或 ./start.sh
```

---

## 三、使用方式

1. 启动后在「图库」页：
   - 点 **扫描文件夹** 选择本地照片目录，或 **上传** 单张照片；
   - 点 **批量处理** 对未处理的照片跑分类 + 标签 + 描述；
   - 用 **类别 / 标签** 筛选照片。
2. 在「生成视频」页：
   - 勾选若干照片，设置每张时长、转场、分辨率、背景音乐等；
   - 点 **生成视频**，完成后可在线预览 / 下载 MP4。

---

## 四、中文视频字幕字体

视频字幕需要中文字体：

- **Windows**：优先使用系统自带的「微软雅黑 / 黑体」；若没有，`install.bat` 会尝试下载 Noto Sans SC 到 `assets/fonts/`。
- **Linux / macOS**：使用系统 Noto Sans CJK / PingFang。
- 若任何中文字体都找不到，视频仍会正常生成，**只是不带字幕**，不会报错。

---

## 五、目录结构

```
photo_manager/
├── install.bat          # Windows 一键装依赖
├── start.bat            # Windows 启动
├── start.sh             # Linux/macOS 启动
├── start.py             # 启动器（开 FastAPI + 浏览器）
├── server.py            # FastAPI 后端
├── requirements.txt     # 依赖清单
├── web/index.html       # 单文件前端
├── src/
│   ├── config.py        # 全局配置（模型 / 类别 / 视频参数）
│   ├── db.py            # SQLite 元数据存储
│   ├── models/          # understander(Qwen2-VL) / classifier(Chinese-CLIP)
│   ├── pipeline/        # 处理流程 / 视频合成 / 可选 AI 动态视频
│   └── utils/           # 图像处理 / 字体探测
├── data/                # 数据库与缩略图（运行时生成）
├── models_cache/        # 模型权重缓存（首次运行时下载）
└── output/              # 生成的视频
```

---

## 六、常见问题

- **处理很慢？** 当前为纯 CPU 推理，单张约数十秒，属正常现象。
- **想换分类类别？** 在「批量处理」页编辑类别列表即可。
- **需要云端 AI 动态视频？** 配置环境变量 `KLING_API_KEY` 或 `RUNWAY_API_KEY`；未配置时自动使用本地静态幻灯片。
