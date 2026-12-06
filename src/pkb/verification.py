"""Citation verification (arm A3). The model only emits passage markers like [S2]; everything shown to the user is rebuilt
here from stored passages:

  * a marker must refer to a passage that was actually provided;
  * every claim-like sentence must carry a valid marker and be SUPPORTED by the passages it cites (lexical containment of
    its content terms, and every number in it must occur in the cited text);
  * unsupported or uncited claim sentences are removed (with enforce=False they are only counted);
  * displayed citations carry document name, version, page, section and the stored excerpt, with the best-matching
    sentence highlighted. None of that comes from the model.

Deterministic and dependency-free by design: it can be unit-tested exhaustively and costs no extra model call. Its weakness
is paraphrase with little word overlap; the evaluation reports how often it removes a correct sentence."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from pkb.models import Citation, Passage
from pkb.textutil import _META_STEMS, content_terms, is_number, sentence_support, split_sentences, token_f1

VERIFIER_VERSION = "verify-v1"
_MARKER_GROUP = re.compile(r"\[\s*S\d+(?:\s*[,;]\s*S\d+)*\s*\]")
_MARKER_NUM = re.compile(r"S(\d+)")
_TRAILING_MARKERS = re.compile(r"([.!?])[ ]*((?:\[\s*S\d+(?:\s*[,;]\s*S\d+)*\s*\][ ]*)+)")
_HEDGE = re.compile(
    r"\b(not (?:covered|mentioned|specified|stated|provided|contain\w*|include\w*|address\w*|described|available|discussed|given)|"
    r"no (?:information|mention|details?|data|evidence)|cannot be (?:determined|answered)|do(?:es)? not (?:say|specify|state|mention|"
    r"provide|contain|cover|describe|give)|unclear|unknown|insufficient|conflict\w*|disagree\w*|differ\w*|older|newer)\b", re.I)
MIN_CLAIM_TERMS = 4
HEDGE_MAX_TERMS = 8  # an uncited sentence is exempt as a hedge only if it is short and has no number
CONTRIBUTION_MIN = 0.2  # a cited passage must share at least this much of the sentence to be displayed for it


def extract_markers(text: str) -> list[int]:
    out: list[int] = []
    for group in _MARKER_GROUP.findall(text):
        out += [int(n) for n in _MARKER_NUM.findall(group)]
    return out


def strip_markers(text: str) -> str:
    t = _MARKER_GROUP.sub("", text)
    t = re.sub(r"\s+([.,;:!?])", r"\1", t)
    return re.sub(r"\s{2,}", " ", t).strip()


@dataclass
class SentenceVerdict:
    index: int
    text: str
    clean: str
    cited: list[int]
    invalid: list[int]
    status: str  # ok | neutral | uncited | unsupported
    support: dict[int, float] = field(default_factory=dict)
    union_support: float = 0.0
    auto_cited: bool = False  # the model gave no marker; the passage that contains the sentence's words was attached instead


@dataclass
class Verification:
    text: str
    citations: list[Citation]
    verdicts: list[SentenceVerdict]
    stats: dict[str, Any]
    removed: list[dict[str, str]]


def _best_sentence(passage_text: str, target: str) -> str:
    sents = split_sentences(passage_text) or [passage_text]
    best = max(sents, key=lambda s: (token_f1(s, target), -len(s)))
    return best if token_f1(best, target) > 0 else sents[0]


def verify_answer(answer: str, passages: list[Passage], *, support_min: float = 0.6, enforce: bool = True) -> Verification:
    verdicts: list[SentenceVerdict] = []
    # A citation written AFTER the full stop ("... gradients. [S1]") belongs to the sentence before it: move it in front of the stop.
    answer = _TRAILING_MARKERS.sub(lambda m: " " + m.group(2).strip() + m.group(1) + " ", answer)
    sentences = split_sentences(answer)
    for i, sent in enumerate(sentences):
        raw = extract_markers(sent)
        valid = list(dict.fromkeys(n for n in raw if 1 <= n <= len(passages)))
        invalid = list(dict.fromkeys(n for n in raw if not 1 <= n <= len(passages)))
        clean = strip_markers(sent)
        # a sentence that cites a passage is always checked; hedges ("not mentioned") are exempt only when they cite nothing
        terms = set(content_terms(clean))
        has_number = any(is_number(t) for t in terms)
        # a number, or a citation next to at least one real content word, makes even a short sentence a claim
        claim_like = len(terms) >= MIN_CLAIM_TERMS or has_number or (bool(valid) and bool(terms - _META_STEMS))
        hedge_exempt = not valid and bool(_HEDGE.search(clean)) and not has_number and len(terms) <= HEDGE_MAX_TERMS
        claim = claim_like and not hedge_exempt
        auto = False
        if claim and not raw and enforce and passages:
            # Small models often forget the [S#] marker. If one retrieved passage contains the sentence's words (and every number),
            # attach it: the sentence is then held to exactly the same support test as a cited one, and the passage is shown to the user.
            best_n, best = max(((n, sentence_support(clean, p.text)) for n, p in enumerate(passages, start=1)), key=lambda t: t[1])
            if best >= support_min:
                valid, auto = [best_n], True
        v = SentenceVerdict(index=i, text=sent, clean=clean, cited=valid, invalid=invalid, status="neutral", auto_cited=auto)
        if claim and not valid:
            v.status = "uncited"
        elif claim:
            v.support = {n: sentence_support(clean, passages[n - 1].text) for n in valid}
            v.union_support = sentence_support(clean, " ".join(passages[n - 1].text for n in valid))
            v.status = "ok" if v.union_support >= support_min else "unsupported"
        verdicts.append(v)

    kept = [v for v in verdicts if v.status in ("ok", "neutral") or not enforce]
    removed = [{"text": v.clean, "reason": v.status} for v in verdicts if v not in kept]

    display: dict[int, int] = {}  # passage number -> displayed citation number (order of first use)
    cite_sentences: dict[int, list[int]] = {}
    cite_targets: dict[int, list[str]] = {}
    parts: list[str] = []
    for k, v in enumerate(kept):
        shown = [n for n in v.cited if len(v.cited) == 1 or v.support.get(n, 0.0) >= CONTRIBUTION_MIN] or list(v.cited)
        if v.status == "neutral" and not shown:
            parts.append(v.clean)
            continue
        marks = []
        for n in shown:
            d = display.setdefault(n, len(display) + 1)
            cite_sentences.setdefault(n, []).append(k)
            cite_targets.setdefault(n, []).append(v.clean)
            marks.append(f"[{d}]")
        parts.append((v.clean + " " + "".join(marks)).strip())

    citations: list[Citation] = []
    for n, d in sorted(display.items(), key=lambda kv: kv[1]):
        p = passages[n - 1]
        citations.append(Citation(n=d, chunk_id=p.chunk_id, document_id=p.document_id, document_name=p.document_name, version=p.version,
                                  page=p.page, heading=p.heading, excerpt=p.text, highlight=_best_sentence(p.text, " ".join(cite_targets[n])),
                                  sentences=cite_sentences[n], doc_date=p.doc_date))
    claims = [v for v in verdicts if v.status != "neutral"]
    stats = {
        "sentences": len(verdicts), "claims": len(claims), "supported": sum(v.status == "ok" for v in verdicts),
        "uncited": sum(v.status == "uncited" for v in verdicts), "unsupported": sum(v.status == "unsupported" for v in verdicts),
        "markers": sum(len(v.cited) + len(v.invalid) for v in verdicts if not v.auto_cited),
        "invalid_markers": sum(len(v.invalid) for v in verdicts), "removed": len(removed), "enforced": enforce,
        "auto_cited": sum(v.auto_cited for v in verdicts),
        "version": VERIFIER_VERSION,
    }
    return Verification(text=" ".join(parts).strip(), citations=citations, verdicts=verdicts, stats=stats, removed=removed)


def conflict_is_grounded(citations: list[Citation]) -> bool:
    """A reported conflict must rest on passages from at least two different documents."""
    return len({c.document_id for c in citations}) >= 2


def verify_note(note: str | None, passages: list[Passage], *, support_min: float = 0.6) -> str | None:
    """The model's free-text description of a conflict: keep only sentences supported by the retrieved passages."""
    if not note:
        return None
    allowed = " ".join(p.text for p in passages)
    kept = [strip_markers(s) for s in split_sentences(note)]
    kept = [s for s in kept if s and (len(set(content_terms(s))) < MIN_CLAIM_TERMS or _HEDGE.search(s) or sentence_support(s, allowed) >= support_min)]
    return " ".join(kept) or None
