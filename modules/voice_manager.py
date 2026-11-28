from modules import fish_audio, storage


def register_voice(audio_bytes, filename, name):
    vid = fish_audio.create_voice(audio_bytes, filename, name)
    storage.save_voice(vid, name)
    return vid


def remove_voice():
    v = storage.get_voice()
    if v:
        fish_audio.delete_voice(v["voice_id"])
    storage.delete_voice()


def test_voice(voice_id, text="Hello, this is a test of my cloned voice."):
    return fish_audio.tts(text, voice_id)
