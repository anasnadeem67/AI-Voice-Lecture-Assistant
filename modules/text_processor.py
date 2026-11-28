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
        sentences += [s.strip() for s in re.split(r"(?<=[.!?।؟])\s+", para.replace("\n", " ")) if s.strip()]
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
