import re
from dataclasses import dataclass


@dataclass
class DocumentChunk:
    chunk_id: str
    document_id: str
    title: str
    domain: str
    level: str
    source: str
    source_type: str
    license: str
    version: str
    text: str

class MarkdownChunker:
    """Parses markdown files with YAML frontmatter into DocumentChunks."""
    
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def parse_document(self, content: str) -> tuple[dict[str, str], str]:
        metadata = {}
        body = content
        
        # Parse YAML frontmatter
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                frontmatter = parts[1]
                body = parts[2]
                for line in frontmatter.strip().split("\n"):
                    if ":" in line:
                        k, v = line.split(":", 1)
                        metadata[k.strip()] = v.strip()
                        
        return metadata, body.strip()

    def chunk_text(self, text: str) -> list[str]:
        # Simple splitting by paragraph/header
        paragraphs = re.split(r'\n\s*\n', text)
        chunks: list[str] = []
        current_chunk: list[str] = []
        current_length = 0
        
        for p in paragraphs:
            p = p.strip()
            if not p:
                continue
            
            p_len = len(p)
            if current_length + p_len > self.chunk_size and current_chunk:
                chunks.append("\n\n".join(current_chunk))
                # keep last paragraph as overlap
                current_chunk = [current_chunk[-1]] if self.chunk_overlap > 0 else []
                current_length = sum(len(c) for c in current_chunk)
                
            current_chunk.append(p)
            current_length += p_len
            
        if current_chunk:
            chunks.append("\n\n".join(current_chunk))
            
        return chunks

    def process_file(self, content: str) -> list[DocumentChunk]:
        metadata, body = self.parse_document(content)
        doc_id = metadata.get("document_id", "unknown-doc")
        
        text_chunks = self.chunk_text(body)
        
        result = []
        for i, text in enumerate(text_chunks):
            result.append(DocumentChunk(
                chunk_id=f"{doc_id}-chunk-{i}",
                document_id=doc_id,
                title=metadata.get("title", "Unknown"),
                domain=metadata.get("domain", "Unknown"),
                level=metadata.get("level", "1, 2, 3"),
                source=metadata.get("source", "Unknown"),
                source_type=metadata.get("source_type", "Unknown"),
                license=metadata.get("license", "Unknown"),
                version=metadata.get("version", "Unknown"),
                text=text
            ))
            
        return result
