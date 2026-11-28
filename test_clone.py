import requests, tomllib

with open(".streamlit/secrets.toml", "rb") as f:
    key = tomllib.load(f)["FISH_API_KEY"]

FILE = "sample.wav"   # apni file ka naam

with open(FILE, "rb") as audio:
    r = requests.post(
        "https://api.fish.audio/model",
        headers={"Authorization": f"Bearer {key}"},
        data={"type": "tts", "title": "Test Voice",
              "train_mode": "fast", "visibility": "private"},
        files=[("voices", (FILE, audio))],
    )
print("Status:", r.status_code)
print(r.text)