import os
import streamlit as st
from modules import storage, voice_manager, fish_audio, text_processor, audio_generator
from modules.pdf_reader import extract_text
from modules.fish_audio import FishError

st.set_page_config(page_title="AI Voice Lecture Assistant", page_icon="🎙️", layout="wide")
st.markdown("""<style>
.card{background:#F3F4F8;border-radius:14px;padding:20px;margin-bottom:12px;border:1px solid #E5E7EB}
.price{font-size:2rem;font-weight:700;color:#4F46E5}
h1{margin-bottom:0}
.side-title{font-size:1.9rem;font-weight:800;margin-bottom:8px}
[data-testid="stSidebar"] div[role="radiogroup"] label{padding:8px 6px}
[data-testid="stSidebar"] div[role="radiogroup"] label p{font-size:1.2rem;font-weight:500}
</style>""", unsafe_allow_html=True)

PAGES = ["Dashboard", "My Voice", "Create Lecture Audio", "My Lectures", "Pricing Plans", "About Project"]
if "page" not in st.session_state:
    st.session_state.page = PAGES[0]


EMOTIONS = {"Normal": "", "Happy": "[happy]", "Sad": "[sad]", "Angry": "[angry]", "Excited": "[excited]", "Surprised": "[surprised]"}
DELIVERY = {"Normal": "", "Whisper": "[whispering]", "Low voice": "[low voice]", "Loud": "[loud]",
            "Shouting": "[shouting]", "Teacher / professional tone": "[professional broadcast tone]"}

STABILITY = {"Default": None, "More stable (consistent)": 0.4, "More expressive": 0.9}


def go(p):
    st.session_state.page = p


with st.sidebar:
    st.markdown("<div class='side-title'>🎙️ Voice Lecture</div>", unsafe_allow_html=True)
    st.radio("Navigate", PAGES, key="page", label_visibility="collapsed")
    st.divider()
    with st.expander("⚙️ Manage Models"):
        st.selectbox("Provider", ["Fish Audio"])
        admin = fish_audio.admin_password()
        unlocked = True
        if admin:
            unlocked = st.text_input("Admin password", type="password", key="adm") == admin
        if unlocked:
            if st.session_state.get("key_msg"):
                st.success(st.session_state.pop("key_msg"))
            nk = st.session_state.get("nk", 0)
            new_key = st.text_area("New API key", key=f"newkey{nk}", height=120,
                                   placeholder="Paste your new Fish Audio API key here.\n\nIt starts with sk-fish-...\n(copy it from your fish.audio account)")
            if st.button("Save API key", disabled=not new_key.strip()):
                storage.set_setting("FISH_API_KEY", new_key.strip())
                st.session_state.nk = nk + 1  # clears the box after saving
                st.session_state.key_msg = "API key updated."
                st.rerun()
            if storage.get_setting("FISH_API_KEY") and st.button("Remove saved key"):
                storage.del_setting("FISH_API_KEY")
                st.info("Saved key removed.")
            if st.button("Test key"):
                try:
                    st.audio(fish_audio.tts("Hello, key is working.", None), format="audio/mp3")
                except FishError as e:
                    st.error(str(e))
            st.caption(f"Active key: {fish_audio.key_info()}")
        else:
            st.caption("Enter admin password to manage the key.")
page = st.session_state.page

st.title("AI Voice Lecture Assistant")
st.caption("Your Personal AI Voice. Your Lectures. Anytime.")
st.divider()
voices = storage.list_voices()
lectures = storage.list_lectures()

# ---------------- Dashboard ----------------
if page == "Dashboard":
    st.subheader("Welcome back 👋")
    c1, c2, c3 = st.columns(3)
    c1.metric("Voice profiles", len(voices))
    c2.metric("Lectures", len(lectures))
    c3.metric("Audio files", sum(1 for l in lectures if l["audio_path"]))
    if voices:
        st.success("Saved voices: " + ", ".join(v["name"] for v in voices))
        st.button("➕ Create new lecture audio", on_click=go, args=("Create Lecture Audio",), type="primary")
    else:
        st.warning("You have not registered your voice yet.")
        st.button("🎤 Go to My Voice", on_click=go, args=("My Voice",), type="primary")
    st.subheader("Recent lectures")
    if not lectures:
        st.info("No lectures yet.")
    for l in lectures[:5]:
        st.markdown(f"<div class='card'><b>{l['title']}</b><br>{l['created']} · {l['status']}</div>", unsafe_allow_html=True)

# ---------------- My Voice ----------------
elif page == "My Voice":
    if st.session_state.get("voice_msg"):
        st.success(st.session_state.pop("voice_msg"))
    fk = st.session_state.get("fk", 0)  # changes after each save -> form fields reset

    with st.expander("➕ Add a voice" if voices else "➕ Add your voice", expanded=not voices):
        tab1, tab2 = st.tabs(["🎤 Clone new voice", "🆔 Use a Voice ID"])
        with tab1:
            st.caption("Record 10–60 seconds of clear speech. Give each voice its own name.")
            name = st.text_input("Voice name", "My Voice", key=f"clone_name{fk}")
            up = st.file_uploader("Upload recording (WAV, MP3, M4A, OGG, OGA, OPUS, FLAC, AAC, WEBM)",
                                  type=["wav", "mp3", "m4a", "flac", "ogg", "oga", "opus", "aac", "webm"], key=f"up{fk}")
            rec = st.audio_input("…or record in browser", key=f"rec{fk}")
            sample = up or rec
            if sample:
                st.audio(sample)
            ok = st.checkbox("I confirm this is my own voice, or I have permission to clone it.", key=f"ok{fk}")
            if st.button("Clone my voice", type="primary", key=f"clone{fk}", disabled=not (sample and ok and name.strip())):
                try:
                    with st.spinner("Uploading to Fish Audio..."):
                        fname = getattr(sample, "name", None) or "recording.wav"
                        voice_manager.register_voice(sample.getvalue(), fname, name.strip())
                    st.session_state.voice_msg = f"✅ Voice \"{name.strip()}\" cloned and saved."
                    st.session_state.fk = fk + 1
                    st.rerun()
                except FishError as e:
                    st.error(str(e))
        with tab2:
            st.caption("Voice ID is on fish.audio: open your voice page and copy the long code from the link after /m/.")
            vid_in = st.text_input("Voice ID", key=f"vid{fk}",
                                   placeholder="Paste Voice ID from fish.audio (e.g. 2c6afd102db845cc865b3262d0ef4d78)")
            vname = st.text_input("Name for this voice", "My Voice", key=f"id_name{fk}")
            if st.button("Save Voice ID", key=f"saveid{fk}", disabled=not vid_in.strip()):
                storage.save_voice(vid_in.strip(), vname.strip() or "My Voice")
                st.session_state.voice_msg = f"✅ Voice \"{vname.strip() or 'My Voice'}\" saved."
                st.session_state.fk = fk + 1
                st.rerun()

    st.subheader("Saved voices")
    if not voices:
        st.info("No voice saved yet.")
    for v in voices:
        with st.container(border=True):
            st.markdown(f"**{v['name']}**  \nAdded {v['created']}")
            st.code(v["voice_id"])
            t1, t2 = st.columns(2)
            if t1.button("🔊 Test voice", key=f"t{v['id']}"):
                try:
                    with st.spinner("Generating test..."):
                        st.audio(voice_manager.test_voice(v["voice_id"]), format="audio/mp3")
                except FishError as e:
                    st.error(str(e))
            if t2.button("🗑️ Remove from app", key=f"r{v['id']}"):
                voice_manager.remove_voice(v["id"])
                st.rerun()

# ---------------- Create Lecture ----------------
elif page == "Create Lecture Audio":
    if not voices:
        st.warning("Please register your voice first.")
        st.button("🎤 Go to My Voice", on_click=go, args=("My Voice",))
        st.stop()
    voice = st.selectbox("Voice", voices, format_func=lambda v: v["name"])
    mode = st.radio("Lecture source", ["📄 Upload file", "✍️ Type / paste text"], horizontal=True)
    text = ""
    if mode.startswith("📄"):
        up = st.file_uploader("Upload lecture (PDF, DOCX, TXT)", type=["pdf", "docx", "txt"])
        title = st.text_input("Lecture title", value=(up.name.rsplit(".", 1)[0] if up else ""))
        if up and st.session_state.get("src") != (up.name, up.size):
            try:
                st.session_state.text = text_processor.clean_text(extract_text(up.name, up.getvalue()))
                st.session_state.src = (up.name, up.size)
            except Exception as e:
                st.error(str(e))
                st.session_state.pop("text", None)
        if up and st.session_state.get("text"):
            text = st.text_area("Extracted text (editable)", key="text", height=300)
    else:
        title = st.text_input("Lecture title", key="title_manual")
        text = st.text_area("Lecture text", key="manual_text", height=300,
                            placeholder="Type or paste your lecture here (English, Roman Urdu, Urdu, or mixed)...")

    if text.strip():
        text = text_processor.clean_text(text)
        lang = text_processor.detect_language(text)  # automatic: english / roman / urdu
        with st.expander("🎛️ Voice style (optional — leave as is for your normal voice)"):
            e1, e2 = st.columns(2)
            emo = e1.selectbox("Emotion", list(EMOTIONS))
            dlv = e2.selectbox("Delivery", list(DELIVERY))
            custom = st.text_input("Custom style (optional)", placeholder="e.g. whisper in small voice")
            stab = st.selectbox("Stability", list(STABILITY), help="More stable = steadier, more consistent voice. More expressive = more variation.")
            volume = st.slider("Volume change (dB)", -10, 10, 0, help="Applied to the final audio.")
            gap = st.slider("Pause after each paragraph (seconds)", 0.0, 3.0, 0.0, 0.5,
                            help="Needs paragraphs: put each paragraph on a new line in your text.")
            sgap = st.slider("Pause after each sentence (seconds)", 0.0, 2.0, 0.0, 0.1,
                             help="Each sentence is generated separately, so lecture generation takes longer.")
            st.caption("Emotion/Delivery depend on the AI model and your voice sample, so use 🔊 Preview style below to hear the effect first. "
                       "You can also type tags inside your text: [pause], [sigh], [laughing], [sad], [excited].")
        tags = [EMOTIONS[emo], DELIVERY[dlv], f"[{custom.strip()}]" if custom.strip() else ""]
        prefix = " ".join(t for t in tags if t)
        temp = STABILITY[stab]
        chunks = text_processor.build_chunks(text, fish_audio.get_max_chars(), prefix, by_paragraph=gap > 0, by_sentence=sgap > 0)
        st.info(f"{len(text.split()):,} words · {len(text):,} characters → **{len(chunks)} chunks** (max {fish_audio.get_max_chars()} chars each)")
        if sgap > 0 and len(chunks) > 60:
            st.warning(f"Sentence pause makes {len(chunks)} separate requests, so this will be slow. Try a shorter text for a demo.")
        speed = st.select_slider("Speech speed", [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.25, 1.5], value=1.0)
        sig = hash((text, speed, lang, prefix, temp, gap > 0, sgap > 0, voice["voice_id"], fish_audio.get_model()))
        if st.session_state.get("sig") != sig:  # text/settings changed -> new lecture, no stale chunks
            st.session_state.sig = sig
            st.session_state.pop("lid", None)
        if st.button("🔊 Preview style (short sample)"):
            try:
                sample = text_processor.build_chunks(text[:400], 250, prefix)[0][0]
                with st.spinner("Generating preview..."):
                    st.audio(fish_audio.tts(sample, voice["voice_id"], speed, lang, 0, temp), format="audio/mp3")
            except FishError as e:
                st.error(str(e))
        if st.button("Generate Lecture Audio", type="primary", disabled=not (title.strip() and chunks)):
            if "lid" not in st.session_state:
                st.session_state.lid = storage.add_lecture(title.strip(), len(chunks), text, voice["name"])
            lid = st.session_state.lid
            bar = st.progress(0, "Generating lecture audio...")
            board = st.empty()
            status = ["Pending"] * len(chunks)
            for i in range(len(chunks)):
                if os.path.exists(audio_generator.chunk_path(lid, i)):
                    status[i] = "Completed"
            failed = False
            for i, (ch, _p) in enumerate(chunks):
                if status[i] != "Completed":
                    status[i] = "Processing"
                    board.text("\n".join(f"Chunk {j+1}: {s_}" for j, s_ in enumerate(status)))
                    try:
                        audio_generator.generate_chunk(lid, i, ch, voice["voice_id"], speed, lang, 0, temp)
                        status[i] = "Completed"
                    except FishError as e:
                        status[i] = "Failed"
                        st.error(f"Chunk {i+1} failed: {e}")
                        failed = True
                        break
                bar.progress((i + 1) / len(chunks))
                board.text("\n".join(f"Chunk {j+1}: {s_}" for j, s_ in enumerate(status)))
            if failed:
                storage.update_lecture(lid, "Failed")
                st.warning("Click Generate again to retry — completed chunks are kept.")
            else:
                try:
                    out = audio_generator.merge(lid, len(chunks), os.path.join(storage.AUDIO_DIR, f"lecture_{lid}.mp3"),
                                           int(gap * 1000), int(sgap * 1000), [k for _, k in chunks], volume)
                    storage.update_lecture(lid, "Completed", out)
                    st.success("Lecture audio ready!")
                    st.session_state.pop("lid")
                    st.audio(out)
                    with open(out, "rb") as f:
                        st.download_button("⬇️ Download MP3", f, file_name=f"{title}.mp3", mime="audio/mpeg")
                except Exception as e:
                    storage.update_lecture(lid, "Failed")
                    st.error(f"Merge failed (is FFmpeg installed?): {e}")

# ---------------- My Lectures ----------------
elif page == "My Lectures":
    if not lectures:
        st.info("No lectures yet.")
    for l in lectures:
        has = l["audio_path"] and os.path.exists(l["audio_path"])
        with st.container(border=True):
            st.markdown(f"**{l['title']}**  \n{l['created']} · {l['status']} · Audio: {'Yes' if has else 'No'}"
                        + (f" · Voice: {l['voice_name']}" if l.get("voice_name") else ""))
            if l.get("content"):
                with st.expander("👁️ View content"):
                    st.text_area("Lecture text", l["content"], height=250, disabled=True,
                                 key=f"c{l['id']}", label_visibility="collapsed")
            if has:
                with st.expander("▶️ Listen"):
                    st.audio(l["audio_path"])
                with open(l["audio_path"], "rb") as f:
                    st.download_button("⬇️ Download", f, file_name=f"{l['title']}.mp3", mime="audio/mpeg", key=f"d{l['id']}")
            if st.button("🗑️ Delete", key=f"x{l['id']}"):
                storage.delete_lecture(l["id"])
                st.rerun()

# ---------------- Pricing ----------------
elif page == "Pricing Plans":
    st.warning("Demonstration only. Plans and prices are examples. No payments are processed.")
    plans = [
        ("Free", "$0", ["Limited voice generation", "Basic lecture upload", "Audio playback", "Basic downloads"], "Current Plan"),
        ("Student", "$5/mo", ["Higher generation allowance", "More lecture processing", "Audio downloads", "Saved voice profile"], "Coming Soon"),
        ("Premium", "$12/mo", ["Higher usage allowance", "More lecture generations", "Priority processing where available", "Extended audio library"], "Contact Us"),
    ]
    for col, (n, p, feats, btn) in zip(st.columns(3), plans):
        with col:
            items = "".join(f"<li>{f}</li>" for f in feats)
            st.markdown(f"<div class='card'><h3>{n}</h3><div class='price'>{p}</div><small>(example)</small><ul>{items}</ul></div>", unsafe_allow_html=True)
            st.button(btn, key=n, disabled=btn != "Contact Us", use_container_width=True)

# ---------------- About ----------------
else:
    st.markdown("""
**AI Voice Lecture Assistant** is a university project. Clone your voice once,
upload PDF/DOCX/TXT lectures, and listen to them in your own voice.

Only clone your own voice or voices you have permission to use.
""")
