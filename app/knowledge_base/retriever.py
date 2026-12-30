import json
from pathlib import Path
from typing import Any

import faiss
import numpy as np

from app.ai.embeddings import EmbeddingService


class Retriever:
    def __init__(self, index_dir: str = "app/knowledge_base/index") -> None:
        self.index_dir = Path(index_dir)
        self.embedder = EmbeddingService()
        self.index: Any = None
        self.metadata: list[dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        index_path = self.index_dir / "faiss.index"
        metadata_path = self.index_dir / "metadata.json"
        
        if not index_path.exists() or not metadata_path.exists():
            return
            
        self.index = faiss.read_index(str(index_path))
        self.metadata = json.loads(metadata_path.read_text())

    def retrieve(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        if self.index is None or not self.metadata:
            return []

        # Embed query
        query_emb = self.embedder.embed_text(query)
        q_matrix = np.array([query_emb], dtype=np.float32)
        
        # We used IndexFlatIP, so we must normalize L2 if we want cosine similarity
        faiss.normalize_L2(q_matrix)
        
        scores, indices = self.index.search(q_matrix, top_k)
        
        results = []
        for i, idx in enumerate(indices[0]):
            if idx != -1 and idx < len(self.metadata):
                chunk_meta = self.metadata[idx].copy()
                chunk_meta["score"] = float(scores[0][i])
                results.append(chunk_meta)
                
        return results
