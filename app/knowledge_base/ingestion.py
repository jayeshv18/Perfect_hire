import json
from pathlib import Path

import faiss
import numpy as np

from app.ai.embeddings import EmbeddingService
from app.knowledge_base.chunker import MarkdownChunker


class KnowledgeBaseIngestor:
    def __init__(self, documents_dir: str = "app/knowledge_base/documents", index_dir: str = "app/knowledge_base/index"):
        self.documents_dir = Path(documents_dir)
        self.index_dir = Path(index_dir)
        self.chunker = MarkdownChunker()
        self.embedder = EmbeddingService()
        
    def ingest(self) -> None:
        self.index_dir.mkdir(parents=True, exist_ok=True)
        
        all_chunks = []
        for file_path in self.documents_dir.glob("*.md"):
            try:
                content = file_path.read_text(encoding="utf-8")
                chunks = self.chunker.process_file(content)
                all_chunks.extend(chunks)
                print(f"Processed {file_path.name}: {len(chunks)} chunks.")
            except Exception as e:  # noqa: BLE001
                print(f"Failed to process {file_path}: {e}")

        if not all_chunks:
            print("No chunks to index.")
            return

        print(f"Total chunks to embed: {len(all_chunks)}")
        texts = [chunk.text for chunk in all_chunks]
        
        # Embed all texts
        print("Generating embeddings...")
        embeddings = self.embedder.embed_documents(texts)
        emb_matrix = np.array(embeddings, dtype=np.float32)

        # Create FAISS Index (L2 distance or Inner Product)
        # We'll use L2 normalized + Inner Product (Cosine Similarity)
        faiss.normalize_L2(emb_matrix)
        dim = emb_matrix.shape[1]
        index = faiss.IndexFlatIP(dim)
        index.add(emb_matrix)

        # Save index
        index_path = self.index_dir / "faiss.index"
        faiss.write_index(index, str(index_path))
        print(f"Saved FAISS index to {index_path}")

        # Save metadata
        metadata_path = self.index_dir / "metadata.json"
        metadata_list = [
            {
                "chunk_id": c.chunk_id,
                "document_id": c.document_id,
                "title": c.title,
                "domain": c.domain,
                "level": c.level,
                "source": c.source,
                "source_type": c.source_type,
                "license": c.license,
                "version": c.version,
                "text": c.text,
            }
            for c in all_chunks
        ]
        metadata_path.write_text(json.dumps(metadata_list, indent=2))
        print(f"Saved metadata to {metadata_path}")

if __name__ == "__main__":
    # Provides explicit local knowledge-base build command as requested
    ingestor = KnowledgeBaseIngestor()
    ingestor.ingest()
