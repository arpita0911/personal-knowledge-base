"""Builds the synthetic evaluation corpus (TXT, Markdown, DOCX and PDF files) from plain-text sources on the target PC.

Sources live in eval/corpus_src/*.src (Markdown-like: '#' headings, '- ' bullets, a line '=== PAGE ===' starts a new PDF page) with a
manifest.yaml naming the output file, format and document date. All text is ASCII and fictional, written for this evaluation."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

import yaml

from pkb.errors import ConfigError
from pkb.evaluation.pdfwriter import build_pdf

PAGE_MARK = "=== PAGE ==="


def load_manifest(src_dir: Path) -> list[dict[str, Any]]:
    try:
        docs = yaml.safe_load((src_dir / "manifest.yaml").read_text(encoding="utf-8"))["documents"]
    except (OSError, KeyError, yaml.YAMLError, TypeError) as exc:
        raise ConfigError(f"cannot read the corpus manifest in {src_dir}: {exc}") from exc
    for d in docs:
        if d.get("format") not in ("md", "txt", "docx", "pdf") or not d.get("source") or not d.get("file"):
            raise ConfigError(f"invalid manifest entry: {d}")
    return docs


def _strip_headings(text: str) -> str:
    return re.sub(r"^#{1,6}\s+", "", text, flags=re.M)


def render(source: str, fmt: str, title: str, out: Path) -> None:
    """Write one corpus file."""
    out.parent.mkdir(parents=True, exist_ok=True)
    pages = [p.strip("\n") for p in source.split(PAGE_MARK)]
    if fmt == "md":
        out.write_text("\n\n".join(p.strip() for p in pages) + "\n", encoding="utf-8")
    elif fmt == "txt":
        out.write_text(_strip_headings("\n\n".join(p.strip() for p in pages)) + "\n", encoding="utf-8")
    elif fmt == "pdf":
        out.write_bytes(build_pdf([_strip_headings(p) for p in pages], title=title))
    elif fmt == "docx":
        import docx

        d = docx.Document()
        d.core_properties.title = title
        for line in "\n\n".join(p.strip() for p in pages).split("\n"):
            m = re.match(r"^(#{1,3})\s+(.*)$", line)
            if m:
                d.add_heading(m.group(2), level=len(m.group(1)))
            elif line.startswith("- "):
                d.add_paragraph(line[2:], style="List Bullet")
            elif line.strip():
                d.add_paragraph(line.strip())
        d.save(str(out))
    else:  # pragma: no cover - guarded by load_manifest
        raise ConfigError(f"unknown format {fmt}")


def build_corpus(src_dir: Path, out_dir: Path) -> list[dict[str, Any]]:
    """Render every document of the manifest into `out_dir`. Returns the manifest entries with the output path and sha256."""
    entries = []
    for d in load_manifest(src_dir):
        source = (src_dir / d["source"]).read_text(encoding="utf-8")
        out = out_dir / d["file"]
        render(source, d["format"], d.get("title", d["file"]), out)
        entries.append({**d, "path": str(out), "sha256": hashlib.sha256(out.read_bytes()).hexdigest()})
    return entries


def corpus_fingerprint(entries: list[dict[str, Any]]) -> str:
    return hashlib.sha256("".join(sorted(e["sha256"] for e in entries)).encode()).hexdigest()[:16]
