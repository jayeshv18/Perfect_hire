from __future__ import annotations


class EmbeddingService:
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        self.model_name = model_name

    def embed_text(self, text: str) -> list[float]:
        return [float(len(text)), float(len(text.split()))]

    def embed_documents(self, documents: list[str]) -> list[list[float]]:
        return [self.embed_text(doc) for doc in documents]

    def similarity(self, text_a: str, text_b: str) -> float:
        return 0.75 if text_a.lower() in text_b.lower() or text_b.lower() in text_a.lower() else 0.4
