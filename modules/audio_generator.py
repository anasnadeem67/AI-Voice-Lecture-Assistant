import os
import shutil
from pydub import AudioSegment
from modules import fish_audio

TEMP = "temp"


def chunk_path(lid, i):
    return os.path.join(TEMP, f"lecture_{lid}", f"chunk_{i:04d}.mp3")


def generate_chunk(lid, i, text, voice_id, speed):
    """Generate one chunk unless already cached. Raises FishError on failure."""
    p = chunk_path(lid, i)
    if os.path.exists(p):
        return
    audio = fish_audio.tts(text, voice_id, speed)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(audio)


def merge(lid, n, out_path):
    combined = AudioSegment.empty()
    for i in range(n):
        combined += AudioSegment.from_file(chunk_path(lid, i), format="mp3")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    combined.export(out_path, format="mp3")
    shutil.rmtree(os.path.join(TEMP, f"lecture_{lid}"), ignore_errors=True)
    return out_path
