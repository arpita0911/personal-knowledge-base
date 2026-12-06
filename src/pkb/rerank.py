"""Rerankers: a cross-encoder (Sentence Transformers, lazy) and a lexical stand-in for tests. Scores are in [0, 1]."""

from __future__ import annotations

import math
from typing import Protocol

from pkb.errors import EmbeddingError
from pkb.textutil import token_f1


class Reranker(Protocol):
    name: str

    def score(self, query: str, passages: list[str]) -> list[float]: ...


def _identity(x):
    return x


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-60.0, min(60.0, x))))


class CrossEncoderReranker:
    def __init__(self, model: str, *, device: str = "auto", batch_size: int = 16):
        self.name = f"cross-encoder:{model}"
        self.model_name, self.device_pref, self.batch_size = model, device, batch_size
        self._model = None

    def _ensure(self):
        if self._model is None:
            try:
                from sentence_transformers import CrossEncoder

                device = self.device_pref
                if device == "auto":
                    import torch

                    device = "cuda" if torch.cuda.is_available() else "cpu"
                self._model = CrossEncoder(self.model_name, device=device)
            except ImportError as exc:
                raise EmbeddingError("sentence-transformers is not installed. Install requirements.txt.") from exc
            except Exception as exc:
                raise EmbeddingError(f"Could not load the reranker model '{self.model_name}': {exc}") from exc
        return self._model

    def _predict(self, pairs):
        """Raw logits. Some cross-encoders apply a sigmoid inside `predict` by default, which would be squashed twice below, so the
        activation is overridden explicitly (the keyword is `activation_fn` in sentence-transformers 4+, `activation_fct` before)."""
        model = self._ensure()
        for kw in ("activation_fn", "activation_fct"):
            try:
                return model.predict(pairs, batch_size=self.batch_size, show_progress_bar=False, **{kw: _identity})
            except TypeError:
                continue
        return model.predict(pairs, batch_size=self.batch_size, show_progress_bar=False)  # shortcut: unknown API, scores may be pre-squashed

    def score(self, query: str, passages: list[str]) -> list[float]:
        if not passages:
            return []
        try:
            raw = self._predict([(query, p) for p in passages])
        except EmbeddingError:
            raise
        except Exception as exc:
            raise EmbeddingError(f"Reranking failed: {exc}") from exc
        return [_sigmoid(float(x)) for x in raw]


class LexicalReranker:
    """Token-F1 between query and passage. Deterministic stand-in used in tests and as a no-model fallback."""

    name = "lexical"

    def score(self, query: str, passages: list[str]) -> list[float]:
        return [token_f1(query, p) for p in passages]


def build_reranker(settings) -> Reranker | None:
    if settings.reranker_backend == "none":
        return None
    return CrossEncoderReranker(settings.reranker_model, device=settings.reranker_device)
