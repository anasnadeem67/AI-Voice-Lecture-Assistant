import os
import shutil
from pydub import AudioSegment
from modules import fish_audio

TEMP = "temp"


def chunk_path(lid, i):
    return os.path.join(TEMP, f"lecture_{lid}", f"chunk_{i:04d}.mp3")


def generate_chunk(lid, i, text, voice_id, speed, lang="english", volume=0, temperature=None):
    """Generate one chunk unless already cached. Raises FishError on failure."""
    p = chunk_path(lid, i)
    if os.path.exists(p):
        return
    audio = fish_audio.tts(text, voice_id, speed, lang, volume, temperature)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(audio)


def merge(lid, n, out_path, para_ms=0, sent_ms=0, kinds=None, gain_db=0):
    """Join chunks. Silence after a sentence = sent_ms; after a paragraph = para_ms (or sent_ms if para_ms is 0)."""
    combined = AudioSegment.empty()
    for i in range(n):
        combined += AudioSegment.from_file(chunk_path(lid, i), format="mp3")
        kind = kinds[i] if kinds else None
        ms = (para_ms or sent_ms) if kind == "paragraph" else sent_ms if kind == "sentence" else 0
        if ms and i < n - 1:
            combined += AudioSegment.silent(duration=ms)
    if gain_db:
        combined = combined + gain_db
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    combined.export(out_path, format="mp3")
    shutil.rmtree(os.path.join(TEMP, f"lecture_{lid}"), ignore_errors=True)
    return out_path
