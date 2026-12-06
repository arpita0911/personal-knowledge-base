"""A tiny dependency-free PDF writer (Helvetica, ASCII text, one explicit page per entry). Used to build the synthetic
evaluation corpus and test PDFs without any PDF library. Not a general-purpose PDF generator."""

from __future__ import annotations

import textwrap


def _esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_pdf(pages: list[str], *, title: str = "", wrap: int = 92, font_size: int = 11) -> bytes:
    """`pages` = text of each page (blank-line separated paragraphs). Returns PDF bytes."""
    objs: list[bytes] = []

    def add(body: bytes) -> int:
        objs.append(body)
        return len(objs)

    font_id = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    page_ids, content_ids = [], []
    leading = font_size + 4
    for text in pages:
        lines: list[str] = []
        for para in text.strip("\n").split("\n\n"):
            for raw in para.split("\n"):
                lines += textwrap.wrap(raw, wrap) or [""]
            lines.append("")
        ops = [f"BT /F1 {font_size} Tf {leading} TL 54 740 Td"]
        if len(lines) > 44:  # one page holds ~44 lines at this size; refuse rather than silently cut text
            raise ValueError(f"page text needs {len(lines)} lines (max 44); shorten it or add a page break")
        for ln in lines:
            ops.append(f"({_esc(ln.encode('ascii', 'replace').decode('ascii'))}) Tj T*")
        ops.append("ET")
        stream = "\n".join(ops).encode("latin-1")
        cid = add(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
        content_ids.append(cid)
        page_ids.append(None)
    # page objects need the pages-tree id; reserve ids first
    pages_id = len(objs) + len(pages) + 1
    for i, cid in enumerate(content_ids):
        page_ids[i] = add(f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 612 792] /Contents {cid} 0 R "
                          f"/Resources << /Font << /F1 {font_id} 0 R >> >> >>".encode("latin-1"))
    kids = " ".join(f"{p} 0 R" for p in page_ids)
    assert add(f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("latin-1")) == pages_id
    info_id = add(f"<< /Title ({_esc(title)}) >>".encode("latin-1", "replace"))
    root_id = add(f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode("latin-1"))

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objs, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root {root_id} 0 R /Info {info_id} 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)
