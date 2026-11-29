import re


def clean_text(text):
    text = text.replace("\r", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _split_hard(s, n):
    return [s[i:i + n] for i in range(0, len(s), n)]


def chunk_text(text, max_chars):
    """Split by characters, keeping sentence boundaries; never exceeds max_chars."""
    sentences = []
    for para in text.split("\n\n"):
        sentences += [s.strip() for s in re.split(r"(?<=[.!?।؟۔])\s+", para.replace("\n", " ")) if s.strip()]
    chunks, cur = [], ""
    for s in sentences:
        if len(s) > max_chars:
            if cur:
                chunks.append(cur); cur = ""
            chunks += _split_hard(s, max_chars)
            continue
        if len(cur) + len(s) + 1 <= max_chars:
            cur = f"{cur} {s}".strip()
        else:
            chunks.append(cur); cur = s
    if cur:
        chunks.append(cur)
    return chunks


ROMAN_URDU_WORDS = set("""hai hain ho hun hoon tha thi the ka ki ke ko mein main se par pe aur ya yeh ye woh wo is us in un
nahi nahin nhi kya kyun kyu kaise kaun kab kahan jab tab agar lekin magar bhi hi to toh tak sirf bohat bahut bohot kuch sab
aap hum tum mera meri mere tera teri tumhara hamara apna apni apne kar karna karte karta karti kiya kiye gaya gayi gaye
liye wala wali wale hota hoti hote raha rahi rahe sakta sakti sakte chahiye chahta ab abhi phir yahan wahan aaj kal""".split())


def detect_language(text):
    """Return 'urdu' (Urdu/Arabic script), 'roman' (Roman Urdu or mixed with Roman Urdu), or 'english'."""
    arabic = sum(1 for ch in text if "\u0600" <= ch <= "\u06FF")
    latin = sum(1 for ch in text if ch.isascii() and ch.isalpha())
    if arabic and arabic >= latin:
        return "urdu"
    words = re.findall(r"[a-zA-Z']+", text.lower())
    if arabic or (words and sum(w in ROMAN_URDU_WORDS for w in words) / len(words) > 0.12):
        return "roman"
    return "english"


_SENT = r"(?<=[.!?।؟۔])\s+"


def build_chunks(text, max_chars, prefix="", by_paragraph=False, by_sentence=False):
    """Return [(chunk_text, kind)] in order. kind is None, "sentence" or "paragraph" = what ends the chunk.
    - prefix (style tag) is put before EVERY sentence so the style holds throughout.
    - by_sentence=True: one chunk per sentence (needed for pauses after sentences).
    - by_paragraph=True: a chunk never crosses a paragraph (new line).
    - every chunk is <= max_chars."""
    pre = f"{prefix} " if prefix else ""
    room = max(max_chars - len(pre), 50)
    chunks, cur = [], ""

    def flush(kind):
        nonlocal cur
        if cur:
            chunks.append((cur, kind))
            cur = ""

    paras = [p.strip() for p in re.split(r"\n+", text) if p.strip()]
    for para in paras:
        sents = [x.strip() for x in re.split(_SENT, para) if x.strip()]
        for si, sent in enumerate(sents):
            last_sent = si == len(sents) - 1
            pieces = [sent] if len(sent) <= room else _split_hard(sent, room)
            for pi, piece in enumerate(pieces):
                t = pre + piece
                if by_sentence:
                    flush(None)
                    cur = t
                    if pi == len(pieces) - 1:
                        flush("paragraph" if last_sent else "sentence")
                    else:
                        flush(None)
                    continue
                if cur and len(cur) + 1 + len(t) > max_chars:
                    flush(None)
                cur = f"{cur} {t}" if cur else t
        if by_paragraph and not by_sentence:
            flush("paragraph")
    flush(None)
    return chunks
