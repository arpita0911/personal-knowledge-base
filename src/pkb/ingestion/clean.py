"""Text cleaning applied to every extracted section before chunking.

Output convention: paragraphs separated by one blank line; soft line wraps inside a paragraph are joined with a space; list
items stay on their own lines. Chunk offsets refer to this cleaned text."""

from __future__ import annotations

import re
import unicodedata

CLEAN_VERSION = "clean-v1"

_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_ZERO_WIDTH = re.compile(r"[​‌‍⁠﻿­]")
_HYPHEN_BREAK = re.compile(r"(?<=[a-z])-\n(?=[a-z])")
_LIST_ITEM = re.compile(r"^\s*(?:[-*•●]\s+|\d{1,3}[.)]\s+)")
_PAGE_NUMBER_LINE = re.compile(r"^\s*(?:page\s+)?\d{1,4}(?:\s*(?:/|of)\s*\d{1,4})?\s*$", re.I)


def clean_text(text: str) -> str:
    t = unicodedata.normalize("NFKC", text.replace("\r\n", "\n").replace("\r", "\n"))
    t = _ZERO_WIDTH.sub("", t)
    t = _CONTROL.sub("", t)
    t = t.replace(" ", " ").replace("\t", " ")
    t = _HYPHEN_BREAK.sub("", t)  # exam-\nple (PDF line-break hyphenation) -> example
    t = re.sub(r"[ ]{2,}", " ", t)
    paragraphs: list[str] = []
    for block in re.split(r"\n\s*\n", t):
        current: list[str] = []
        for line in block.split("\n"):
            line = line.strip()
            if not line:
                continue
            if _LIST_ITEM.match(line):
                if current:
                    paragraphs.append(" ".join(current))
                    current = []
                paragraphs.append(line)
            else:
                current.append(line)
        if current:
            paragraphs.append(" ".join(current))
    return "\n\n".join(p for p in paragraphs if p)


def strip_markdown(text: str) -> str:
    """Light Markdown de-markup: keeps words, drops emphasis markers, link targets, images and table rulers."""
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"(\*\*|__)(.+?)\1", r"\2", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", t)
    t = re.sub(r"`([^`\n]+)`", r"\1", t)
    t = re.sub(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$", "", t, flags=re.M)  # table rulers
    t = re.sub(r"^\s*>\s?", "", t, flags=re.M)
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    return t


def remove_page_furniture(pages: list[str]) -> list[str]:
    """Drop running headers/footers and bare page numbers that repeat across pages (only the first/last two lines of a page)."""
    if len(pages) < 3:
        return [_drop_page_numbers(p) for p in pages]
    norm = lambda line: re.sub(r"\d+", "#", line.strip().lower())  # noqa: E731
    counts: dict[str, int] = {}
    edge_lines: list[set[str]] = []
    for p in pages:
        lines = [ln for ln in p.split("\n") if ln.strip()]
        edge = set(norm(ln) for ln in (lines[:2] + lines[-2:]) if len(ln.strip()) <= 90)
        edge_lines.append(edge)
        for e in edge:
            counts[e] = counts.get(e, 0) + 1
    repeated = {e for e, n in counts.items() if n >= max(3, int(0.6 * len(pages) + 0.5)) and e != "#"}
    out = []
    for p in pages:
        lines = [ln for ln in p.split("\n")]
        keep = []
        nonempty = [i for i, ln in enumerate(lines) if ln.strip()]
        edge_idx = set(nonempty[:2] + nonempty[-2:])
        for i, ln in enumerate(lines):
            if i in edge_idx and norm(ln) in repeated:
                continue
            keep.append(ln)
        out.append(_drop_page_numbers("\n".join(keep)))
    return out


def _drop_page_numbers(page: str) -> str:
    lines = page.split("\n")
    nonempty = [i for i, ln in enumerate(lines) if ln.strip()]
    for i in (nonempty[:1] + nonempty[-1:]):
        if _PAGE_NUMBER_LINE.match(lines[i]):
            lines[i] = ""
    return "\n".join(lines)
