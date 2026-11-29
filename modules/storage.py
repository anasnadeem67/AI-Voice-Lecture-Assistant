"""SQLite metadata + local file paths. NOTE: Streamlit Cloud disk is not permanent."""
import os
import sqlite3
from datetime import datetime

DB = "data/app.db"
AUDIO_DIR = "generated_audio"


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def _c():
    os.makedirs("data", exist_ok=True)
    os.makedirs(AUDIO_DIR, exist_ok=True)
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS voices(id INTEGER PRIMARY KEY AUTOINCREMENT, voice_id TEXT UNIQUE, name TEXT, created TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS lectures(id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, created TEXT, status TEXT, audio_path TEXT, chunks INTEGER)")
    c.execute("CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT)")
    for col in ("content", "voice_name"):  # upgrade older databases
        try:
            c.execute(f"ALTER TABLE lectures ADD COLUMN {col} TEXT")
        except sqlite3.OperationalError:
            pass
    old = c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='voice'").fetchone()
    if old and not c.execute("SELECT 1 FROM voices").fetchone():  # migrate single old voice
        for r in c.execute("SELECT voice_id, name, created FROM voice").fetchall():
            c.execute("INSERT OR IGNORE INTO voices(voice_id,name,created) VALUES(?,?,?)", tuple(r))
    c.commit()
    return c


# ---- settings
def get_setting(k):
    with _c() as c:
        r = c.execute("SELECT v FROM settings WHERE k=?", (k,)).fetchone()
        return r["v"] if r else None


def set_setting(k, v):
    with _c() as c:
        c.execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (k, v))


def del_setting(k):
    with _c() as c:
        c.execute("DELETE FROM settings WHERE k=?", (k,))


# ---- voices (many allowed)
def save_voice(voice_id, name):
    with _c() as c:
        c.execute("INSERT OR REPLACE INTO voices(voice_id,name,created) VALUES(?,?,?)", (voice_id, name, _now()))


def list_voices():
    with _c() as c:
        return [dict(r) for r in c.execute("SELECT * FROM voices ORDER BY id DESC")]


def delete_voice(row_id):
    with _c() as c:
        c.execute("DELETE FROM voices WHERE id=?", (row_id,))


# ---- lectures
def add_lecture(title, chunks, content="", voice_name=""):
    with _c() as c:
        cur = c.execute("INSERT INTO lectures(title,created,status,audio_path,chunks,content,voice_name) VALUES(?,?,?,?,?,?,?)",
                        (title, _now(), "Processing", None, chunks, content, voice_name))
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
