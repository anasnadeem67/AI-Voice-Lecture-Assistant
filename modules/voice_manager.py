import io
from pydub import AudioSegment
from modules import fish_audio, storage


def register_voice(audio_bytes, filename, name):
    ext = filename.lower().rsplit(".", 1)[-1]
    if ext not in ("wav", "mp3", "m4a"):  # convert other formats to WAV first
        try:
            buf = io.BytesIO()
            AudioSegment.from_file(io.BytesIO(audio_bytes)).export(buf, format="wav")
            audio_bytes, filename = buf.getvalue(), "voice.wav"
        except Exception as e:
            raise fish_audio.FishError(f"Could not convert .{ext} file (is FFmpeg installed?): {e}")
    vid = fish_audio.create_voice(audio_bytes, filename, name)
    storage.save_voice(vid, name)
    return vid


def remove_voice(row_id):
    storage.delete_voice(row_id)  # removes the saved profile only


def test_voice(voice_id, text="Hello, this is a test of my cloned voice."):
    return fish_audio.tts(text, voice_id)
