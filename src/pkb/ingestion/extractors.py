"""Text extraction for PDF, DOCX, TXT and Markdown. Heavy libraries (pypdf, python-docx) are imported lazily.

PDF: one Section per page (real page numbers). DOCX: one Section per heading (no page numbers: Word pagination is not stored in
the file). Markdown: one Section per heading. TXT: one Section. Scanned PDFs without a text layer are rejected (no OCR)."""

from __future__ import annotations

import re
from pathlib import Path

from pkb.errors import ExtractionError, UnsupportedFile
from pkb.ingestion.clean import clean_text, remove_page_furniture, strip_markdown
from pkb.models import ExtractedDocument, Section

EXTRACTOR_VERSION = "extract-v1"
SUPPORTED = {".pdf": "pdf", ".docx": "docx", ".txt": "txt", ".md": "md", ".markdown": "md"}
MIN_TEXT_CHARS = 20


def file_type_for(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED:
        raise UnsupportedFile(f"Files of type '{ext or 'unknown'}' are not supported.")
    return SUPPORTED[ext]


def decode_text(raw: bytes) -> str:
    if b"\x00" in raw[:4096]:
        raise ExtractionError("The file looks binary, not text.")
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    raise ExtractionError("The text encoding could not be determined.")  # pragma: no cover - latin-1 never fails


def extract(path: Path, file_type: str) -> ExtractedDocument:
    try:
        doc = {"pdf": _pdf, "docx": _docx, "md": _markdown, "txt": _txt}[file_type](path)
    except ExtractionError:
        raise
    except ImportError as exc:
        raise ExtractionError(f"A required library is missing for {file_type} files ({exc.name}). Install requirements.txt.") from exc
    except Exception as exc:  # corrupt files raise many library-specific errors
        raise ExtractionError(f"Could not read the {file_type.upper()} file: {type(exc).__name__}: {exc}") from exc
    if sum(len(s.text) for s in doc.sections) < MIN_TEXT_CHARS:
        raise ExtractionError("No extractable text was found in the file.")
    return doc


# ---- PDF ---------------------------------------------------------------------------------------------------------
def _pdf(path: Path) -> ExtractedDocument:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    if reader.is_encrypted:
        try:
            if not reader.decrypt(""):
                raise ExtractionError("The PDF is password-protected.")
        except ExtractionError:
            raise
        except Exception as exc:
            raise ExtractionError("The PDF is encrypted and could not be opened.") from exc
    raw_pages = [(p.extract_text() or "") for p in reader.pages]
    pages = remove_page_furniture(raw_pages)
    sections = [Section(text=clean_text(t), page=i + 1, heading="", index=i) for i, t in enumerate(pages)]
    sections = [s for s in sections if s.text]
    title = ""
    try:
        title = (reader.metadata.title or "").strip() if reader.metadata else ""
    except Exception:
        pass
    return ExtractedDocument(sections=sections, page_count=len(raw_pages), title=title)


# ---- DOCX --------------------------------------------------------------------------------------------------------
def _docx(path: Path) -> ExtractedDocument:
    import docx
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    d = docx.Document(str(path))
    sections: list[Section] = []
    heading, buf = "", []

    def flush() -> None:
        text = clean_text("\n\n".join(buf))
        if text:
            sections.append(Section(text=text, page=None, heading=heading, index=len(sections)))

    for child in d.element.body.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            p = Paragraph(child, d)
            text = p.text.strip()
            style = (p.style.name if p.style is not None else "") or ""
            if text and (style.startswith("Heading") or style == "Title"):
                flush()
                buf = []
                heading = text
            elif text:
                buf.append(text)
        elif tag == "tbl":
            t = Table(child, d)
            for row in t.rows:
                cells = []
                for c in row.cells:
                    if c.text.strip() and c.text.strip() not in cells:
                        cells.append(c.text.strip())
                if cells:
                    buf.append("- " + " | ".join(cells))
    flush()
    title = ""
    try:
        title = (d.core_properties.title or "").strip()
    except Exception:
        pass
    return ExtractedDocument(sections=sections, page_count=None, title=title)


# ---- Markdown / text ------------------------------------------------------------------------------------------
_ATX = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")


def _markdown(path: Path) -> ExtractedDocument:
    text = decode_text(path.read_bytes())
    sections: list[Section] = []
    heading, buf, in_fence = "", [], False

    def flush() -> None:
        body = clean_text(strip_markdown("\n".join(buf)))
        if body:
            sections.append(Section(text=body, page=None, heading=heading, index=len(sections)))

    title = ""
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        m = None if in_fence else _ATX.match(line)
        if m:
            flush()
            buf = []
            heading = strip_markdown(m.group(2)).strip()
            title = title or heading
        else:
            buf.append(line)
    flush()
    return ExtractedDocument(sections=sections, page_count=None, title=title)


def _txt(path: Path) -> ExtractedDocument:
    text = clean_text(decode_text(path.read_bytes()))
    title = text.split("\n", 1)[0][:100] if text else ""
    return ExtractedDocument(sections=[Section(text=text, page=None, heading="", index=0)] if text else [], page_count=None, title=title)
