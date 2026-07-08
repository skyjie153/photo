"""本地照片智能分类 / 打标签 / 描述生成 / 视频合成 —— Streamlit 应用入口。"""
import os
import time

import streamlit as st

from src import config
from src.db import (
    init_db, list_photos, get_unprocessed, get_all_categories,
    get_all_tags, delete_photo,
)
from src.ingest import scan_folder, import_paths, save_upload, is_image
from src.pipeline import process as process_pipeline
from src.pipeline import video as video_pipeline

st.set_page_config(page_title="照片智能管家", page_icon="📷", layout="wide")
init_db()


def _thumb_path(rec):
    if rec.get("thumb"):
        return os.path.join(config.DATA_DIR, rec["thumb"])
    return rec.get("path")


def sidebar():
    st.sidebar.title("⚙️ 设置")
    st.sidebar.caption(f"设备：{config.DEVICE.upper()} ｜ 理解引擎：MiniCPM-V-2.6 ｜ 分类：Chinese-CLIP")
    st.sidebar.caption("首次处理会下载模型权重（约 3–4GB），请耐心等待。")

    st.sidebar.subheader("分类类别")
    cats_text = st.sidebar.text_area(
        "每行一个类别", value="\n".join(config.DEFAULT_CATEGORIES), height=180,
        help="用于零样本分类。修改后点击「批量处理」时生效。",
    )
    categories = [c.strip() for c in cats_text.splitlines() if c.strip()]
    if "其他" not in categories:
        categories.append("其他")

    st.sidebar.subheader("视频参数")
    duration = st.sidebar.slider("每张照片时长(秒)", 1.0, 10.0, config.VIDEO_DEFAULTS["duration_per_photo"], 0.5)
    transition = st.sidebar.selectbox("转场", ["crossfade", "fade", "none"], index=0)
    td = st.sidebar.slider("转场时长(秒)", 0.0, 2.0, config.VIDEO_DEFAULTS["transition_duration"], 0.1)
    burn = st.sidebar.checkbox("烧入字幕", config.VIDEO_DEFAULTS["burn_subtitle"])
    bgm_vol = st.sidebar.slider("背景音乐音量", 0.0, 1.0, config.VIDEO_DEFAULTS["bgm_volume"], 0.05)
    dynamic = st.sidebar.checkbox("AI 动态视频(需云端密钥)", False,
                                  help="开启后会尝试调用云端图生视频；无密钥时自动回退静态幻灯片。")

    return categories, {
        "duration_per_photo": duration, "transition": transition,
        "transition_duration": td, "burn_subtitle": burn, "bgm_volume": bgm_vol,
    }, dynamic


categories, video_params, dynamic_mode = sidebar()


def tab_library():
    st.header("📚 图库")
    col1, col2 = st.columns([3, 1])
    with col2:
        st.subheader("导入照片")
        uploaded = st.file_uploader("拖拽/选择图片", type=["jpg", "jpeg", "png", "webp", "bmp"], accept_multiple_files=True)
        if uploaded:
            paths = [save_upload(f) for f in uploaded]
            bar = st.progress(0, "导入中…")
            import_paths(paths, progress=lambda i, t, n: bar.progress(i / t, f"导入 {n}"))
            st.success(f"已导入 {len(paths)} 张")
            st.rerun()
        folder = st.text_input("或扫描本地文件夹路径")
        if st.button("扫描并导入") and folder and os.path.isdir(folder):
            paths = scan_folder(folder)
            if paths:
                bar = st.progress(0, "导入中…")
                import_paths(paths, progress=lambda i, t, n: bar.progress(i / t, f"导入 {n}"))
                st.success(f"已导入 {len(paths)} 张")
                st.rerun()
            else:
                st.warning("该文件夹未找到图片")

    with col1:
        cats = get_all_categories()
        tags = get_all_tags()
        fcol1, fcol2 = st.columns(2)
        cat_filter = fcol1.selectbox("按类别筛选", ["全部"] + [c for c, _ in cats])
        tag_filter = fcol2.selectbox("按标签筛选", ["全部"] + [t for t, _ in tags])
        recs = list_photos(
            filter_category=None if cat_filter == "全部" else cat_filter,
            filter_tag=None if tag_filter == "全部" else tag_filter,
        )
        st.caption(f"共 {len(recs)} 张（已处理 {sum(1 for r in recs if r['processed'])} 张）")
        if not recs:
            st.info("还没有照片，请先从右侧导入。")
            return
        cols = st.columns(4)
        for i, r in enumerate(recs):
            with cols[i % 4]:
                tp = _thumb_path(r)
                if tp and os.path.exists(tp):
                    st.image(tp, use_container_width=True)
                else:
                    st.image(r["path"], use_container_width=True)
                st.caption(f"**{r['category'] or '未分类'}**")
                if r.get("caption"):
                    st.write(r["caption"])
                if r.get("tags"):
                    st.write("🏷️ " + " ".join(f"`{t}`" for t in r["tags"][:6]))
                if st.button("删除", key=f"del_{r['id']}"):
                    delete_photo(r["path"])
                    st.rerun()


def tab_process():
    st.header("🛠️ 批量处理")
    unprocessed = get_unprocessed()
    st.write(f"待处理照片：**{len(unprocessed)}** 张")
    if not unprocessed:
        st.info("没有待处理照片。可先在「图库」导入，或已处理完。")
        return
    if st.button("🚀 开始处理（分类 + 标签 + 描述）", type="primary"):
        bar = st.progress(0, "准备模型…")
        status = st.empty()
        try:
            def cb(i, t, name):
                bar.progress(i / t, f"处理中 {i}/{t}：{os.path.basename(name)}")
                status.caption(f"正在理解：{name}")
            process_pipeline.process_photos(
                [r["path"] for r in unprocessed],
                categories=categories, progress=cb,
            )
            bar.progress(1.0, "完成")
            st.success("处理完成！可到「图库」查看结果。")
        except Exception as e:
            st.error(f"处理出错：{e}")


def tab_video():
    st.header("🎬 生成视频")
    recs = list_photos(processed_only=True)
    if not recs:
        st.info("请先在「批量处理」中处理照片，再回来生成视频。")
        return

    options = {r["path"]: f"{r['filename']}（{r['category'] or '未分类'}）" for r in recs}
    selected = st.multiselect("选择要合成视频的照片（按顺序）", list(options.keys()),
                              format_func=lambda p: options[p])
    if not selected:
        st.warning("请至少选择一张照片。")
        return

    sort_by = st.radio("排序方式", ["选择顺序", "拍摄时间", "文件名"], horizontal=True)
    if sort_by == "拍摄时间":
        selected = sorted(selected, key=lambda p: (options and (next((r for r in recs if r["path"] == p), {}) or {}).get("taken_at") or ""))
    elif sort_by == "文件名":
        selected = sorted(selected)

    bgm_file = st.file_uploader("背景音乐（可选，mp3）", type=["mp3"])
    bgm_path = None
    if bgm_file:
        bgm_path = os.path.join(config.ASSETS_DIR, "bgm_user.mp3")
        with open(bgm_path, "wb") as f:
            f.write(bgm_file.getbuffer())
        video_params["bgm_path"] = bgm_path

    st.write(f"将生成 {len(selected)} 张照片的视频，参数："
             f"时长 {video_params['duration_per_photo']}s/张，转场 {video_params['transition']}，"
             f"字幕 {'开' if video_params['burn_subtitle'] else '关'}。")

    if st.button("🎞️ 生成视频", type="primary"):
        photos = [{"path": p, "caption": (next((r for r in recs if r["path"] == p), {}) or {}).get("caption", "")} for p in selected]
        out_name = f"video_{int(time.time())}.mp4"
        out_path = os.path.join(config.OUTPUT_DIR, out_name)
        with st.spinner("正在合成视频…"):
            try:
                video_pipeline.build_video(photos, out_path, video_params)
                st.success("视频生成完成！")
                st.video(out_path)
                with open(out_path, "rb") as f:
                    st.download_button("⬇️ 下载视频", f, file_name=out_name, mime="video/mp4")
            except Exception as e:
                st.error(f"视频生成失败：{e}")


tabs = st.tabs(["📚 图库", "🛠️ 批量处理", "🎬 生成视频"])
with tabs[0]:
    tab_library()
with tabs[1]:
    tab_process()
with tabs[2]:
    tab_video()
