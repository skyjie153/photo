"""本地照片智能管家 —— FastAPI 后端。

提供 REST 接口（导入/分类/打标签/描述/生成视频）并托管前端 index.html。
前端可直接双击打开（file://），也可访问 http://127.0.0.1:8000/ 。
"""
import os
import time
import json
import shutil
import threading

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

from src import config
from src.db import (
    init_db, list_photos, get_unprocessed, get_all_categories,
    get_all_tags, get_photo, get_photo_by_id, delete_photo_by_id,
)
from src.ingest import scan_folder, import_paths, save_upload
from src.pipeline import process as process_pipeline
from src.pipeline import video as video_pipeline

init_db()

app = FastAPI(title="照片智能管家 API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # 本地使用，允许 file:// 前端跨域访问
    allow_methods=["*"],
    allow_headers=["*"],
)

WEB_INDEX = os.path.join(config.BASE_DIR, "web", "index.html")

# 后台任务状态（处理 / 视频生成共用）
task = {
    "kind": None, "running": False, "progress": 0.0, "status": "idle",
    "total": 0, "done": 0, "message": "", "result": None, "error": None,
}


def _progress(i, t, name):
    task["progress"] = (i / t) if t else 0.0
    task["done"] = i
    task["total"] = t
    task["message"] = name


@app.get("/")
def index():
    return FileResponse(WEB_INDEX)


@app.post("/api/scan")
def api_scan(folder: str = Form(...)):
    if not os.path.isdir(folder):
        raise HTTPException(400, "文件夹不存在")
    paths = scan_folder(folder)
    added = import_paths(paths)
    return {"scanned": len(paths), "added": added}


@app.post("/api/upload")
async def api_upload(files: list[UploadFile] = File(...)):
    paths = []
    for f in files:
        content = await f.read()
        dest = os.path.join(config.SAMPLES_DIR, "uploads", os.path.basename(f.filename))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as w:
            w.write(content)
        paths.append(dest)
    added = import_paths(paths)
    return {"added": added, "total": len(paths)}


@app.get("/api/photos")
def api_photos(category: str = None, tag: str = None, processed: int = None):
    po = None if processed is None else bool(processed)
    recs = list_photos(filter_category=category, filter_tag=tag, processed_only=po)
    return {"photos": recs, "count": len(recs)}


@app.get("/api/categories")
def api_categories():
    return {"categories": get_all_categories()}


@app.get("/api/tags")
def api_tags():
    return {"tags": get_all_tags()}


@app.get("/api/thumb/{pid}")
def api_thumb(pid: int):
    rec = get_photo_by_id(pid)
    if not rec:
        raise HTTPException(404, "not found")
    tp = os.path.join(config.DATA_DIR, rec["thumb"]) if rec.get("thumb") else rec.get("path")
    if not tp or not os.path.exists(tp):
        raise HTTPException(404, "no thumb")
    return FileResponse(tp)


@app.delete("/api/photo/{pid}")
def api_delete(pid: int):
    delete_photo_by_id(pid)
    return {"ok": True}


@app.post("/api/process")
def api_process(categories: str = Form(""), force: bool = Form(False)):
    cats = [c.strip() for c in categories.splitlines() if c.strip()] or config.DEFAULT_CATEGORIES
    unprocessed = get_unprocessed()
    if not unprocessed:
        return {"started": False, "message": "没有待处理照片"}
    task.update({
        "kind": "process", "running": True, "progress": 0.0, "status": "running",
        "total": len(unprocessed), "done": 0, "message": "开始处理…",
        "result": None, "error": None,
    })

    def worker():
        try:
            process_pipeline.process_photos(
                [r["path"] for r in unprocessed], categories=cats, force=force, progress=_progress
            )
        except Exception as e:
            task["error"] = str(e)
        finally:
            task["running"] = False
            task["progress"] = 1.0
            task["status"] = "error" if task["error"] else "done"

    threading.Thread(target=worker, daemon=True).start()
    return {"started": True}


@app.get("/api/task")
def api_task():
    return task


@app.post("/api/generate_video")
def api_generate_video(
    paths: str = Form(...),
    params: str = Form("{}"),
    bgm: UploadFile = File(None),
    dynamic: bool = Form(False),
):
    path_list = json.loads(paths)
    p = json.loads(params)
    if bgm and bgm.filename:
        bgm_path = os.path.join(config.ASSETS_DIR, "bgm_user.mp3")
        with open(bgm_path, "wb") as f:
            shutil.copyfileobj(bgm.file, f)
        p["bgm_path"] = bgm_path

    out_name = f"video_{int(time.time())}.mp4"
    out_path = os.path.join(config.OUTPUT_DIR, out_name)
    photos = [{"path": x, "caption": (get_photo(x) or {}).get("caption", "")} for x in path_list]

    task.update({
        "kind": "video", "running": True, "progress": 0.0, "status": "running",
        "total": len(photos), "done": 0, "message": "合成视频中…",
        "result": None, "error": None,
    })

    def worker():
        try:
            working = list(photos)
            if dynamic:
                from src.pipeline import video_ai
                try:
                    clips = video_ai.generate_dynamic_clips([x["path"] for x in working])
                    if clips:
                        # 有云端动态片段时直接用它们；否则回退静态幻灯片
                        working = [{"path": c, "caption": (get_photo(c) or {}).get("caption", "")} for c in clips]
                except Exception:
                    pass
            video_pipeline.build_video(working, out_path, p)
            task["result"] = {"url": f"/api/video/{out_name}", "name": out_name}
        except Exception as e:
            task["error"] = str(e)
        finally:
            task["running"] = False
            task["progress"] = 1.0
            task["status"] = "error" if task["error"] else "done"
            task["running"] = False
            task["progress"] = 1.0

    threading.Thread(target=worker, daemon=True).start()
    return {"started": True, "name": out_name}


@app.get("/api/video/{name}")
def api_video(name: str):
    path = os.path.join(config.OUTPUT_DIR, os.path.basename(name))
    if not os.path.exists(path):
        raise HTTPException(404, "not found")
    return FileResponse(path, media_type="video/mp4", filename=name)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=False)
