import io
import fitz  # PyMuPDF
import docx


def read_pdf(data):
    doc = fitz.open(stream=data, filetype="pdf")
    paras = []
    for page in doc:  # one block = one paragraph; join wrapped lines so sentences are not cut
        for b in page.get_text("blocks", sort=True):
            if b[6] == 0:
                t = " ".join(b[4].split())
                if t:
                    paras.append(t)
    text = "\n\n".join(paras)
    if not text.strip():
        raise ValueError("No readable text found. This looks like a scanned PDF; OCR is not currently supported.")
    return text


def read_docx(data):
    d = docx.Document(io.BytesIO(data))
    return "\n\n".join(p.text.strip() for p in d.paragraphs if p.text.strip())


def read_txt(data):
    for enc in ("utf-8", "utf-16", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return ""


def extract_text(name, data):
    ext = name.lower().rsplit(".", 1)[-1]
    text = {"pdf": read_pdf, "docx": read_docx, "txt": read_txt}.get(ext, lambda d: "")(data)
    if not text.strip():
        raise ValueError("The document is empty or unsupported.")
    return text
