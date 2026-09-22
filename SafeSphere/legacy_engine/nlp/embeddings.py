"""Semantic similarity with graceful fallback.

Uses sentence-transformers when available (and loadable) and otherwise falls
back to a deterministic hybrid lexical scorer so the system always works
offline and never depends on model downloads for core functionality.
"""

from __future__ import annotations

import math
import re

from app.config import security as security_cfg

_TOKEN = re.compile(r"[A-Za-z0-9+#./_-]+")


def _tokens(text: str) -> set[str]:
    return {t.lower() for t in _TOKEN.findall(text)}


def lexical_similarity(a: str, b: str) -> float:
    """Deterministic token-overlap similarity, robust to ordering and length."""
    if not a or not b:
        return 0.0
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0
    inter = ta & tb
    if not inter:
        return 0.0
    # containment + jaccard blend, biased to shorter document containment
    containment = len(inter) / min(len(ta), len(tb))
    jaccard = len(inter) / (len(ta) | len(tb))
    return 0.7 * containment + 0.3 * jaccard


def _cosine(a: list[float], b: list[float]) -> float:
    denom = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    if denom == 0:
        return 0.0
    return sum(x * y for x, y in zip(a, b)) / denom


class SemanticScorer:
    """Hybrid semantic + lexical similarity engine."""

    def __init__(self, use_embeddings: bool | None = None) -> None:
        if use_embeddings is None:
            use_embeddings = bool(security_cfg()["nlp"]["use_embeddings"])
        self._model = None
        self._model_name = str(security_cfg()["nlp"]["embedding_model"])
        if use_embeddings:
            try:
                from sentence_transformers import SentenceTransformer

                self._model = SentenceTransformer(self._model_name)
            except Exception:
                self._model = None

    @property
    def available(self) -> bool:
        return self._model is not None

    def encode(self, text: str) -> list[float]:
        if self._model is not None:
            vec = self._model.encode([text], normalize_embeddings=True)[0]
            return [float(v) for v in vec]
        raise RuntimeError("embedding model unavailable")

    def similarity(self, a: str, b: str) -> float:
        lex = lexical_similarity(a, b)
        if self._model is None:
            return lex
        vec_a = self._model.encode([a], normalize_embeddings=True)[0]
        vec_b = self._model.encode([b], normalize_embeddings=True)[0]
        sem = _cosine(list(vec_a), list(vec_b))
        # Hybrid: semantic dominates, lexical confirms technical tokens.
        return 0.75 * sem + 0.25 * lex