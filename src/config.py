"""全局配置：路径、模型、类别、视频参数。"""
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 数据与缓存
DATA_DIR = os.path.join(BASE_DIR, "data")
THUMB_DIR = os.path.join(DATA_DIR, "thumbs")
DB_PATH = os.path.join(DATA_DIR, "photos.db")
MODELS_CACHE = os.path.join(BASE_DIR, "models_cache")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
SAMPLES_DIR = os.path.join(BASE_DIR, "samples")

for _d in (DATA_DIR, THUMB_DIR, MODELS_CACHE, OUTPUT_DIR, ASSETS_DIR, SAMPLES_DIR):
    os.makedirs(_d, exist_ok=True)

# 设备：本环境无 GPU，统一 CPU
DEVICE = "cpu"
TORCH_DTYPE = "float16"

# 统一理解引擎（中文 VLM，端侧优化，开放可免登录下载）
# 说明：MiniCPM-V-2_6 为受限(gated)仓库，需登录授权；改用 Qwen2-VL-2B-Instruct，
# 原生中文、完全开放、约 2.2B，CPU 可跑。
UNDERSTANDER_MODEL = "Qwen/Qwen2-VL-2B-Instruct"
UNDERSTANDER_REVISION = "main"

# 分类器（Chinese-CLIP 零样本）
CLASSIFIER_MODEL = "OFA-Sys/chinese-clip-vit-base-patch16"

# 默认用户类别（可在 UI 中编辑）
DEFAULT_CATEGORIES = [
    "人物", "风景", "美食", "宠物", "建筑",
    "植物", "动物", "文档", "运动", "夜景", "其他",
]
CLASSIFY_THRESHOLD = 0.0  # 相似度低于此值归为「其他」

# 支持的图片格式
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff")

# 缩略图尺寸
THUMB_SIZE = (320, 320)

# 视频默认参数
VIDEO_DEFAULTS = {
    "duration_per_photo": 3.0,     # 每张照片时长（秒）
    "transition": "crossfade",     # crossfade / fade / none
    "transition_duration": 0.8,    # 转场时长（秒）
    "resolution": (1280, 720),     # 输出分辨率
    "fps": 25,
    "burn_subtitle": True,         # 是否烧入字幕
    "bgm_volume": 0.4,             # 背景音乐音量 0-1
    "font_size": 36,
}

# 中文字体（已确认系统存在 Noto Sans CJK）
CJK_FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"

# AI 动态视频（可选，云端）
DYNAMIC_VIDEO_PROVIDER = os.environ.get("DYNAMIC_VIDEO_PROVIDER", "kling")
KLING_API_KEY = os.environ.get("KLING_API_KEY", "")
RUNWAY_API_KEY = os.environ.get("RUNWAY_API_KEY", "")
