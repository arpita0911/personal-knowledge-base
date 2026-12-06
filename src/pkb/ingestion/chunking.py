"""Sentence-aware chunking with overlap. Chunks are contiguous slices of the cleaned section text, never cross a section
(= a PDF page or a heading section), and carry exact character offsets, page and heading metadata."""

from __future__ import annotations

import re
from dataclasses import dataclass

from pkb.models import ChunkDraft, Section

CHUNKER_VERSION = "chunk-v2"
_SENTENCE = re.compile(r".+?(?:(?<=[.!?])[\"')\]]*(?=\s|$)|$)", re.S)
MIN_SECTION_CHARS = 20


# A full stop after one of these does not end a sentence ("Environ. Sustainability", "B.Tech (Hons.) CSE", "Dr. Rao").
_ABBREV = frozenset("""hons environ dr mr mrs ms prof sr jr st vs etc eg ie no nos fig figs approx dept univ inc ltd co ph pvt govt asst assoc
mgmt engg sci tech jan feb mar apr jun jul aug sep sept oct nov dec""".split())


@dataclass(frozen=True)
class ChunkParams:
    chunk_chars: int = 900
    overlap_chars: int = 150
    min_chunk_chars: int = 120
    whole_section_factor: float = 1.75  # a section (PDF page) up to this many chunk_chars stays ONE chunk: grade cards, forms and
    # resume pages lose their meaning when a header ("Semester 1") is separated from its figures ("SGPA 9.00")


def sentence_spans(text: str) -> list[tuple[int, int]]:
    """(start, end) of each sentence in `text` (a cleaned section: paragraphs separated by blank lines). Very long
    sentences without punctuation are returned whole; the caller splits them."""
    spans: list[tuple[int, int]] = []
    for para in re.finditer(r"[^\n]+", text):
        for m in _SENTENCE.finditer(para.group(0)):
            if m.group(0).strip():
                a, b = para.start() + m.start(), para.start() + m.end()
                while a < b and text[a] == " ":  # spans start at the first character and end after the last one
                    a += 1
                while b > a and text[b - 1] == " ":
                    b -= 1
                if b > a:
                    spans.append((a, b))
    return _merge_false_breaks(text, spans)


def _merge_false_breaks(text: str, spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Re-join sentences that were split after an abbreviation or before a lower-case continuation (same paragraph only)."""
    out: list[tuple[int, int]] = []
    for a, b in spans:
        if out and "\n" not in text[out[-1][1]:a]:
            pa, pb = out[-1]
            last = re.sub(r"[^\w.]", "", text[pa:pb].rsplit(None, 1)[-1]).rstrip(".").rsplit(".", 1)[-1].lower()
            if last in _ABBREV or (len(last) == 1 and last.isalpha()) or text[a].islower():
                out[-1] = (pa, b)
                continue
        out.append((a, b))
    return out


def _split_long(text: str, start: int, end: int, limit: int) -> list[tuple[int, int]]:
    """Split an over-long span on word boundaries into pieces of at most `limit` characters."""
    out, a = [], start
    while end - a > limit:
        cut = text.rfind(" ", a + limit // 2, a + limit)
        cut = cut if cut > a else a + limit
        out.append((a, cut))
        a = cut + (1 if cut < end and text[cut] == " " else 0)
    out.append((a, end))
    return out


def chunk_section(section: Section, params: ChunkParams, first_idx: int) -> list[ChunkDraft]:
    text = section.text
    if len(text.strip()) < MIN_SECTION_CHARS:
        return []
    if len(text) <= params.chunk_chars * params.whole_section_factor:
        return [ChunkDraft(idx=first_idx, text=text.strip(), page_start=section.page, page_end=section.page, heading=section.heading,
                           section_idx=section.index, char_start=0, char_end=len(text))]
    units: list[tuple[int, int]] = []
    for a, b in sentence_spans(text):
        units += _split_long(text, a, b, params.chunk_chars) if b - a > params.chunk_chars else [(a, b)]
    if not units:
        return []

    groups: list[list[tuple[int, int]]] = []
    cur: list[tuple[int, int]] = []
    for u in units:
        if cur and u[1] - cur[0][0] > params.chunk_chars:
            groups.append(cur)
            # overlap: carry trailing sentences totalling <= overlap_chars, never the whole previous chunk
            carry: list[tuple[int, int]] = []
            for prev in reversed(cur[1:]):
                if u[1] - prev[0] > params.chunk_chars or cur[-1][1] - prev[0] > params.overlap_chars:
                    break
                carry.insert(0, prev)
            cur = carry
        cur.append(u)
    if cur:
        groups.append(cur)

    # merge a tiny trailing chunk into its predecessor (same section)
    if len(groups) > 1 and groups[-1][-1][1] - groups[-1][0][0] < params.min_chunk_chars:
        last = groups.pop()
        prev_end = groups[-1][-1][1]
        groups[-1] += [u for u in last if u[0] >= prev_end]

    drafts: list[ChunkDraft] = []
    for g in groups:
        a, b = g[0][0], g[-1][1]
        drafts.append(ChunkDraft(idx=first_idx + len(drafts), text=text[a:b].strip(), page_start=section.page, page_end=section.page,
                                 heading=section.heading, section_idx=section.index, char_start=a, char_end=b))
    return drafts


def chunk_sections(sections: list[Section], params: ChunkParams) -> list[ChunkDraft]:
    out: list[ChunkDraft] = []
    for s in sections:
        out += chunk_section(s, params, len(out))
    return out
