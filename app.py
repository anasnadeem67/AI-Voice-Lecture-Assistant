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
</style>""", unsafe_allow_html=True)

PAGES = ["Dashboard", "My Voice", "Create Lecture Audio", "My Lectures", "Pricing Plans", "About Project"]
if "page" not in st.session_state:
    st.session_state.page = PAGES[0]


def go(p):
    st.session_state.page = p


with st.sidebar:
    st.markdown("## 🎙️ Voice Lecture")
    st.radio("Navigate", PAGES, key="page")
page = st.session_state.page

st.title("AI Voice Lecture Assistant")
st.caption("Your Personal AI Voice. Your Lectures. Anytime.")
st.divider()
voice = storage.get_voice()
lectures = storage.list_lectures()

# ---------------- Dashboard ----------------
if page == "Dashboard":
    st.subheader("Welcome back 👋")
    c1, c2, c3 = st.columns(3)
    c1.metric("Voice profile", "Registered ✅" if voice else "Not set")
    c2.metric("Lectures", len(lectures))
    c3.metric("Audio files", sum(1 for l in lectures if l["audio_path"]))
    if voice:
        st.success(f"Voice saved: **{voice['name']}** (since {voice['created']})")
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
    if voice:
        st.success(f"Registered voice: **{voice['name']}**")
        st.code(f"Voice ID: {voice['voice_id']}")
        if st.button("🔊 Test my cloned voice"):
            try:
                with st.spinner("Generating test..."):
                    st.audio(voice_manager.test_voice(voice["voice_id"]), format="audio/mp3")
            except FishError as e:
                st.error(str(e))
        if st.button("🗑️ Delete voice profile"):
            voice_manager.remove_voice()
            st.rerun()
        st.divider()
        st.caption("To replace your voice, delete it first and register a new one.")
    else:
        st.info("Clone once. Your Voice ID is saved and reused for every lecture. Record 10–60 seconds of clear speech.")
        name = st.text_input("Voice name", "My Voice")
        up = st.file_uploader("Upload recording (WAV, MP3, M4A, FLAC, OGG)", type=["wav", "mp3", "m4a", "flac", "ogg"])
        rec = st.audio_input("…or record in browser")
        sample = up or rec
        if sample:
            st.audio(sample)
        ok = st.checkbox("I confirm this is my own voice, or I have permission to clone it.")
        if st.button("Clone my voice", type="primary", disabled=not (sample and ok and name.strip())):
            try:
                with st.spinner("Uploading to Fish Audio..."):
                    fname = getattr(sample, "name", None) or "recording.wav"
                    vid = voice_manager.register_voice(sample.getvalue(), fname, name.strip())
                st.success(f"Voice cloned! ID: {vid}")
                st.rerun()
            except FishError as e:
                st.error(str(e))

        st.divider()
        st.markdown("*Already have a Voice ID?* (made on fish.audio website)")
        vid_in = st.text_input("Voice ID", value="2c6afd102db845cc865b3262d0ef4d78")
        vname = st.text_input("Name for this voice", "My Fish Voice")
        if st.button("Save Voice ID", disabled=not vid_in.strip()):
            storage.save_voice(vid_in.strip(), vname.strip() or "My Fish Voice")
            st.rerun()


# ---------------- Create Lecture ----------------
elif page == "Create Lecture Audio":
    if not voice:
        st.warning("Please register your voice first.")
        st.button("🎤 Go to My Voice", on_click=go, args=("My Voice",))
        st.stop()
    up = st.file_uploader("Upload lecture (PDF, DOCX, TXT)", type=["pdf", "docx", "txt"])
    title = st.text_input("Lecture title", value=(up.name.rsplit(".", 1)[0] if up else ""))
    if up and st.session_state.get("src") != (up.name, up.size):
        try:
            st.session_state.text = text_processor.clean_text(extract_text(up.name, up.getvalue()))
            st.session_state.src = (up.name, up.size)
            st.session_state.pop("lid", None)
        except Exception as e:
            st.error(str(e))
            st.session_state.pop("text", None)
    if st.session_state.get("text"):
        text = st.text_area("Extracted text (editable)", key="text", height=300)
        max_chars = fish_audio.get_max_chars()
        chunks = text_processor.chunk_text(text, max_chars)
        st.info(f"{len(text):,} characters → **{len(chunks)} chunks** (max {max_chars} chars each)")
        speed = st.select_slider("Speech speed", [0.8, 0.9, 1.0, 1.1, 1.25, 1.5], value=1.0)
        if st.button("Generate Lecture Audio", type="primary", disabled=not (title.strip() and chunks)):
            if "lid" not in st.session_state:
                st.session_state.lid = storage.add_lecture(title.strip(), len(chunks))
            lid = st.session_state.lid
            bar = st.progress(0, "Generating lecture audio...")
            board = st.empty()
            status = ["Pending"] * len(chunks)
            for i in range(len(chunks)):
                if os.path.exists(audio_generator.chunk_path(lid, i)):
                    status[i] = "Completed"
            failed = False
            for i, ch in enumerate(chunks):
                if status[i] != "Completed":
                    status[i] = "Processing"
                    board.text("\n".join(f"Chunk {j+1}: {s}" for j, s in enumerate(status)))
                    try:
                        audio_generator.generate_chunk(lid, i, ch, voice["voice_id"], speed)
                        status[i] = "Completed"
                    except FishError as e:
                        status[i] = "Failed"
                        st.error(f"Chunk {i+1} failed: {e}")
                        failed = True
                        break
                bar.progress((i + 1) / len(chunks))
                board.text("\n".join(f"Chunk {j+1}: {s}" for j, s in enumerate(status)))
            if failed:
                storage.update_lecture(lid, "Failed")
                st.warning("Click Generate again to retry — completed chunks are kept.")
            else:
                try:
                    out = audio_generator.merge(lid, len(chunks), os.path.join(storage.AUDIO_DIR, f"lecture_{lid}.mp3"))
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
            st.markdown(f"**{l['title']}**  \n{l['created']} · {l['status']} · Audio: {'Yes' if has else 'No'}")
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
**AI Voice Lecture Assistant** is a university project. Clone your voice once with Fish Audio,
upload PDF/DOCX/TXT lectures, and listen to them in your own voice.

**Stack:** Python · Streamlit · Fish Audio API · PyMuPDF · python-docx · Requests · pydub/FFmpeg · SQLite

Only clone your own voice or voices you have permission to use.
""")
