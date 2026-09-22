"""NLP exports."""

from app.nlp.embeddings import SemanticScorer, lexical_similarity
from app.nlp.llm_client import LLMClient
from app.nlp.ner import NERExtractor

__all__ = ["LLMClient", "NERExtractor", "SemanticScorer", "lexical_similarity"]