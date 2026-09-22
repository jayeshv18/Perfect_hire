from __future__ import annotations

from typing import Any

import numpy as np
from sentence_transformers import SentenceTransformer


class EmbeddingService:
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        self.model_name = model_name
        self._model = None

    @property
    def model(self) -> Any:
        if self._model is None:
            try:
                self._model = SentenceTransformer(self.model_name, local_files_only=True)
            except OSError as e:
                raise RuntimeError(
                    f"Embedding model is not installed locally. "
                    f"Please run `python -c \"from sentence_transformers import SentenceTransformer; SentenceTransformer('{self.model_name}')\"` "
                    f"to download it once before executing the application offline. Error: {e}"
                )
        return self._model

    def embed_text(self, text: str) -> list[float]:
        emb = self.model.encode(text)
        return [float(x) for x in emb.tolist()]

    def embed_documents(self, documents: list[str]) -> list[list[float]]:
        embs = self.model.encode(documents)
        return [[float(x) for x in doc] for doc in embs.tolist()]

    def similarity(self, text_a: str, text_b: str) -> float:
        emb_a = self.model.encode(text_a)
        emb_b = self.model.encode(text_b)
        dot_product = np.dot(emb_a, emb_b)
        norm_a = np.linalg.norm(emb_a)
        norm_b = np.linalg.norm(emb_b)
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return float(dot_product / (norm_a * norm_b))
