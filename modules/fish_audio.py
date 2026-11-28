"""Fish Audio API wrapper (Requests). Endpoints: POST /model (create voice), POST /v1/tts, DELETE /model/{id}."""
import os
import requests
import streamlit as st

BASE = "https://api.fish.audio"


class FishError(Exception):
    pass


def _key():
    try:
        k = st.secrets["FISH_API_KEY"]
    except Exception:
        k = os.getenv("FISH_API_KEY")
    if not k:
        raise FishError("FISH_API_KEY not set. Add it in Streamlit Secrets.")
    return k


def _secret(name, default):
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name, default)


def get_model():
    return str(_secret("FISH_MODEL", "s2.1-pro-free"))


def get_max_chars():
    return int(_secret("MAX_CHARS_PER_REQUEST", 1500))


def _raise(r):
    if r.status_code in (401, 402, 403):
        raise FishError(f"Fish error {r.status_code}: {r.text[:300]}")
    if r.status_code == 402:
        raise FishError("Insufficient credits on Fish Audio account.")
    if r.status_code == 429:
        raise FishError("Rate limit reached. Wait and retry.")
    raise FishError(f"Fish Audio error {r.status_code}: {r.text[:300]}")


def create_voice(audio_bytes, filename, title):
    """Upload sample, return voice (model) id."""
    try:
        r = requests.post(
            f"{BASE}/model",
            headers={"Authorization": f"Bearer {_key()}"},
            data={"type": "tts", "title": title, "train_mode": "fast", "visibility": "private"},
            files=[("voices", (filename, audio_bytes))],
            timeout=180,
        )
    except requests.RequestException as e:
        raise FishError(f"Network error: {e}")
    if r.status_code not in (200, 201):
        _raise(r)
    vid = r.json().get("_id")
    if not vid:
        raise FishError(f"No voice ID in response: {r.text[:200]}")
    return vid


def delete_voice(voice_id):
    try:
        r = requests.delete(f"{BASE}/model/{voice_id}",
                            headers={"Authorization": f"Bearer {_key()}"}, timeout=60)
        return r.status_code in (200, 204)
    except requests.RequestException:
        return False


def tts(text, voice_id, speed=1.0, fmt="mp3"):
    """Return audio bytes for text using the cloned voice."""
    body = {"text": text, "reference_id": voice_id, "format": fmt,
            "prosody": {"speed": speed, "volume": 0}}
    try:
        r = requests.post(
            f"{BASE}/v1/tts",
            headers={"Authorization": f"Bearer {_key()}", "Content-Type": "application/json",
                     "model": get_model()},
            json=body, timeout=180,
        )
    except requests.RequestException as e:
        raise FishError(f"Network error: {e}")
    if r.status_code != 200:
        _raise(r)
    if not r.content:
        raise FishError("Empty audio returned.")
    return r.content
