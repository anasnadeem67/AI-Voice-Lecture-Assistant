# AI Voice Lecture Assistant
Clone your voice once with Fish Audio, upload lectures (PDF/DOCX/TXT), get one MP3 in your voice.

## Run locally
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
# Install FFmpeg: Windows `winget install ffmpeg` | Mac `brew install ffmpeg` | Linux `sudo apt install ffmpeg`
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # then put your real FISH_API_KEY
streamlit run app.py
```

## Deploy on Streamlit Community Cloud
1. `git init && git add . && git commit -m "init"`; create a GitHub repo and push (secrets.toml is git-ignored).
2. Go to share.streamlit.io → New app → select repo, branch, main file `app.py`.
3. Advanced settings → Secrets, paste:
   ```
   FISH_API_KEY = "your_api_key"
   ```
4. Deploy. `packages.txt` installs FFmpeg automatically.

## Change API key
Sidebar > Manage Models > paste new key > Save. (Optional: set `ADMIN_PASSWORD` in Secrets to lock this.)

## Important notes
- **Persistence:** Streamlit Cloud's disk is reset on reboot/redeploy, so the SQLite DB and audio files can be lost.
  For permanent storage, move `storage.py` to an external DB/bucket (e.g. Supabase). Locally everything persists.
- `MAX_CHARS_PER_REQUEST` (default 1500) is a conservative value; check Fish Audio docs and raise it if allowed.
- Scanned PDFs are not supported (no OCR).
- Never commit your API key or voice recordings.
