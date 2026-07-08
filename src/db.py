"""SQLite 元数据存储：照片记录、标签、类别、描述、处理结果。"""
import os
import sqlite3
import json

from src import config


def _conn():
    os.makedirs(config.DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = _conn()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS photos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            path TEXT UNIQUE NOT NULL,
            filename TEXT,
            width INTEGER,
            height INTEGER,
            taken_at TEXT,
            thumb TEXT,
            tags TEXT,           -- JSON 数组
            category TEXT,
            caption TEXT,
            processed INTEGER DEFAULT 0,
            updated_at TEXT
        )
        """
    )
    conn.commit()
    conn.close()


def _row_to_dict(r):
    if r is None:
        return None
    d = dict(r)
    try:
        d["tags"] = json.loads(d["tags"]) if d["tags"] else []
    except Exception:
        d["tags"] = []
    return d


def add_photo(path, filename=None, width=None, height=None, taken_at=None, thumb=""):
    conn = _conn()
    conn.execute(
        """INSERT OR IGNORE INTO photos
           (path, filename, width, height, taken_at, thumb, processed, updated_at)
           VALUES (?,?,?,?,?,?,0, datetime('now'))""",
        (path, filename or os.path.basename(path), width, height, taken_at, thumb),
    )
    conn.commit()
    conn.close()


def get_photo(path):
    conn = _conn()
    r = conn.execute("SELECT * FROM photos WHERE path=?", (path,)).fetchone()
    conn.close()
    return _row_to_dict(r)


def get_photo_by_id(pid):
    conn = _conn()
    r = conn.execute("SELECT * FROM photos WHERE id=?", (pid,)).fetchone()
    conn.close()
    return _row_to_dict(r)


def delete_photo_by_id(pid):
    conn = _conn()
    conn.execute("DELETE FROM photos WHERE id=?", (pid,))
    conn.commit()
    conn.close()


def update_result(path, caption, tags, category):
    conn = _conn()
    conn.execute(
        """UPDATE photos SET caption=?, tags=?, category=?, processed=1, updated_at=datetime('now')
           WHERE path=?""",
        (caption, json.dumps(tags, ensure_ascii=False), category, path),
    )
    conn.commit()
    conn.close()


def list_photos(filter_category=None, filter_tag=None, processed_only=None):
    sql = "SELECT * FROM photos WHERE 1=1"
    args = []
    if filter_category:
        sql += " AND category=?"
        args.append(filter_category)
    if filter_tag:
        sql += " AND tags LIKE ?"
        args.append(f'%"{filter_tag}"%')
    if processed_only is True:
        sql += " AND processed=1"
    elif processed_only is False:
        sql += " AND processed=0"
    sql += " ORDER BY taken_at DESC, id DESC"
    conn = _conn()
    rows = conn.execute(sql, args).fetchall()
    conn.close()
    return [_row_to_dict(r) for r in rows]


def get_unprocessed():
    return list_photos(processed_only=False)


def delete_photo(path):
    conn = _conn()
    conn.execute("DELETE FROM photos WHERE path=?", (path,))
    conn.commit()
    conn.close()


def get_all_categories():
    conn = _conn()
    rows = conn.execute(
        "SELECT category, COUNT(*) c FROM photos WHERE processed=1 GROUP BY category ORDER BY c DESC"
    ).fetchall()
    conn.close()
    return [(r["category"], r["c"]) for r in rows]


def get_all_tags():
    conn = _conn()
    rows = conn.execute("SELECT tags FROM photos WHERE processed=1").fetchall()
    conn.close()
    counts = {}
    for r in rows:
        try:
            for t in json.loads(r["tags"]):
                counts[t] = counts.get(t, 0) + 1
        except Exception:
            continue
    return sorted(counts.items(), key=lambda x: -x[1])
