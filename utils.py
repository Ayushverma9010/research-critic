"""Utility helpers for the Scientific Mentor app."""

from io import BytesIO


def extract_text_from_upload(uploaded_file) -> tuple[str, str]:
    """Return (text, title_hint) from a Streamlit uploaded file."""
    name = uploaded_file.name or "upload"
    raw = uploaded_file.read()

    if name.lower().endswith(".pdf"):
        try:
            import fitz

            doc = fitz.open(stream=raw, filetype="pdf")
            pages = [page.get_text("text") or "" for page in doc]
            doc.close()
            text = "\n".join(pages).strip()
            if text:
                title_hint = name.rsplit(".", 1)[0]
                return text, title_hint
        except Exception:
            pass
        try:
            from pypdf import PdfReader

            reader = PdfReader(BytesIO(raw))
            pages = [page.extract_text() or "" for page in reader.pages]
            text = "\n".join(pages).strip()
            title_hint = name.rsplit(".", 1)[0]
            return text, title_hint
        except Exception as exc:
            raise ValueError(f"Could not read PDF: {exc}") from exc

    for encoding in ("utf-8", "latin-1"):
        try:
            text = raw.decode(encoding)
            return text.strip(), name.rsplit(".", 1)[0]
        except UnicodeDecodeError:
            continue

    raise ValueError("Could not decode uploaded file as text.")
