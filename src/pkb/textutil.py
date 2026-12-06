"""Small, dependency-free text helpers shared by chunking, retrieval, verification and evaluation."""

from __future__ import annotations

import re
import unicodedata

STOPWORDS = frozenset("""
a about above after again against all also am an and any are aren as at be because been before being below between both but by can
could did do does doing down during each few for from further had has have having he her here hers him his how i if in into is it its
itself just me more most my no nor not of off on once only or other our ours out over own same she should so some such than that the
their theirs them then there these they this those through to too under until up us very was we were what when where which while who
whom why will with would you your yours also per via etc eg ie use used using may might shall
""".split())

_NUM_COMMA = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")
_TOKEN = re.compile(r"\d+(?:\.\d+)?|[a-z][a-z0-9_]*")
_SENT_SPLIT = re.compile(r"(?<=[.!?])[\"')\]]*\s+(?=[\"'(\[]?[A-Z0-9])|\n+")
_WS = re.compile(r"\s+")


def normalize_ws(text: str) -> str:
    return _WS.sub(" ", text).strip()


def normalize_for_match(text: str) -> str:
    """Lower-case, NFKC, single spaces: used to compare gold quotes with extracted text."""
    return normalize_ws(unicodedata.normalize("NFKC", text)).lower()


def stem(word: str) -> str:
    """A deliberately light, consistent suffix stripper (not linguistically complete): rate/rates/rated -> rat."""
    w = word
    if len(w) > 4 and w.endswith("ies"):
        w = w[:-3] + "y"
    elif w.endswith("sses") and len(w) > 5:
        w = w[:-2]
    elif w.endswith(("ches", "shes", "xes", "zes")) and len(w) > 5:
        w = w[:-2]
    elif w.endswith("ing") and len(w) > 5:
        w = w[:-3]
    elif w.endswith("ed") and len(w) > 4:
        w = w[:-2]
    elif w.endswith("s") and not w.endswith("ss") and len(w) > 3:
        w = w[:-1]
    if w.endswith("e") and len(w) > 4:
        w = w[:-1]
    return w


def tokens(text: str) -> list[str]:
    """Lower-cased word and number tokens (thousand separators removed from numbers)."""
    return _TOKEN.findall(_NUM_COMMA.sub("", unicodedata.normalize("NFKC", text).lower()))


def is_number(tok: str) -> bool:
    return tok[:1].isdigit()


def content_terms(text: str, *, min_len: int = 3) -> list[str]:
    """Stemmed non-stopword tokens (numbers kept), in order, duplicates preserved."""
    out = []
    for t in tokens(text):
        if is_number(t):
            out.append(t)
        elif len(t) >= min_len and t not in STOPWORDS:
            out.append(stem(t))
    return out


_ABBREVIATIONS = {"sem": "semester", "sems": "semesters", "yr": "year", "yrs": "years"}
_ABBR_RE = re.compile(r"\b(" + "|".join(_ABBREVIATIONS) + r")\b", re.I)


def expand_abbreviations(text: str) -> str:
    """Expand a few very common short forms in a QUESTION ("sem 1" -> "semester 1") so they match the full words in documents."""
    return _ABBR_RE.sub(lambda m: _ABBREVIATIONS[m.group(1).lower()], text)


def numbers_in(text: str) -> set[str]:
    return {t for t in tokens(text) if is_number(t)}


_SOFT_WRAP = re.compile(r"\n(?![\n\-*•]|\d+[.)]\s)")


def split_sentences(text: str) -> list[str]:
    """Sentence split that joins soft-wrapped lines (PDF/plain text) but keeps list items and paragraphs apart."""
    parts = [normalize_ws(p) for p in _SENT_SPLIT.split(_SOFT_WRAP.sub(" ", text))]
    return [p for p in parts if p]


# Words that talk ABOUT sources ("one document says...", "another gives...") rather than state content. They are ignored when
# checking whether a sentence is supported by the passage it cites; otherwise comparison phrasing would always look unsupported.
META_WORDS = frozenset("""document documents source sources passage passages text paper papers author authors state states stated say says said
give gives given mention mentions mentioned report reports reported according another other older newer version versions both
first second former latter respectively however whereas while differ differs different differently disagree disagrees""".split())
_META_STEMS = frozenset(stem(w) for w in META_WORDS)


def _number_key(tok: str) -> str:
    """Canonical form of a number token: 9.00, 9.0 and 9 are the same value."""
    if "." in tok:
        tok = tok.rstrip("0").rstrip(".")
    return tok.lstrip("0") or "0" if tok.replace(".", "", 1).isdigit() else tok


def sentence_support(sentence: str, passage: str) -> float:
    """Containment of the sentence's content terms in the passage, in [0, 1]. 0 if a number in the sentence is absent
    from the passage. Used by the citation verifier."""
    terms = [t for t in content_terms(sentence) if t not in _META_STEMS]
    if not terms:
        return 0.0
    p_terms = set(content_terms(passage))
    p_numbers = {_number_key(t) for t in p_terms if is_number(t)}
    if any(is_number(t) and _number_key(t) not in p_numbers for t in terms):
        return 0.0
    # numbers match by value ("9.0" = "9.00"), words by stem
    uniq = {_number_key(t) if is_number(t) else t for t in terms}
    have = {_number_key(t) if is_number(t) else t for t in p_terms}
    return len(uniq & have) / len(uniq)


def token_f1(a: str, b: str) -> float:
    """Token-level F1 between two texts over stemmed content terms (used by the independent evaluation checks)."""
    ta, tb = content_terms(a), content_terms(b)
    if not ta or not tb:
        return 0.0
    from collections import Counter

    ca, cb = Counter(ta), Counter(tb)
    overlap = sum((ca & cb).values())
    if overlap == 0:
        return 0.0
    p, r = overlap / len(ta), overlap / len(tb)
    return 2 * p * r / (p + r)


def truncate(text: str, n: int) -> str:
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"
