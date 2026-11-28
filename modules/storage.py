"""SQLite metadata + local file paths. NOTE: Streamlit Cloud disk is not permanent."""
import os
import sqlite3
from datetime import datetime

DB = "data/app.db"
AUDIO_DIR = "generated_audio"


def _c():
    os.makedirs("data", exist_ok=True)
    os.makedirs(AUDIO_DIR, exist_ok=True)
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS voice(id INTEGER PRIMARY KEY CHECK(id=1), voice_id TEXT, name TEXT, created TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS lectures(id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, created TEXT, status TEXT, audio_path TEXT, chunks INTEGER)")
    return c


def save_voice(voice_id, name):
    with _c() as c:
        c.execute("INSERT OR REPLACE INTO voice VALUES(1,?,?,?)", (voice_id, name, datetime.now().strftime("%Y-%m-%d %H:%M")))


def get_voice():
    with _c() as c:
        r = c.execute("SELECT * FROM voice WHERE id=1").fetchone()
        return dict(r) if r else None


def delete_voice():
    with _c() as c:
        c.execute("DELETE FROM voice")


def add_lecture(title, chunks):
    with _c() as c:
        cur = c.execute("INSERT INTO lectures(title,created,status,audio_path,chunks) VALUES(?,?,?,?,?)",
                        (title, datetime.now().strftime("%Y-%m-%d %H:%M"), "Processing", None, chunks))
        return cur.lastrowid


def update_lecture(lid, status, audio_path=None):
    with _c() as c:
        c.execute("UPDATE lectures SET status=?, audio_path=COALESCE(?,audio_path) WHERE id=?", (status, audio_path, lid))


def list_lectures():
    with _c() as c:
        return [dict(r) for r in c.execute("SELECT * FROM lectures ORDER BY id DESC")]


def delete_lecture(lid):
    with _c() as c:
        r = c.execute("SELECT audio_path FROM lectures WHERE id=?", (lid,)).fetchone()
        if r and r["audio_path"] and os.path.exists(r["audio_path"]):
            os.remove(r["audio_path"])
        c.execute("DELETE FROM lectures WHERE id=?", (lid,))
