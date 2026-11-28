import requests, tomllib

with open(".streamlit/secrets.toml", "rb") as f:
    key = tomllib.load(f)["FISH_API_KEY"]

print("Key length:", len(key), "| starts with:", key[:8])

r = requests.post(
    "https://api.fish.audio/v1/tts",
    headers={"Authorization": f"Bearer {key}", "model": "s2.1-pro-free"},
    json={"text": "Hello! Welcome to Fish Audio.", "format": "mp3"},
)
print("Status:", r.status_code)
if r.status_code == 200:
    open("test.mp3", "wb").write(r.content)
    print("Success! test.mp3 ban gayi")
else:
    print(r.text)