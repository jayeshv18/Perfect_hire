"""NER helpers with graceful fallback to heuristics (spaCy optional)."""

from __future__ import annotations

import re

_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_URL = re.compile(r"(https?://[^\s]+|www\.[^\s]+|linkedin\.com/[^\s]+|github\.com/[^\s]+)")


class NERExtractor:
    """Optional spaCy-backed extraction; falls back to regex + heuristics."""

    def __init__(self) -> None:
        self._nlp = None
        try:
            import spacy

            self._nlp = spacy.load("en_core_web_sm")
        except Exception:
            self._nlp = None

    @property
    def available(self) -> bool:
        return self._nlp is not None

    def email(self, text: str) -> str:
        m = _EMAIL.search(text)
        return m.group(0) if m else ""

    def urls(self, text: str) -> list[str]:
        return [u.rstrip(".,;)]") for u in _URL.findall(text)]

    def person_name(self, text: str) -> str:
        if self._nlp is not None:
            doc = self._nlp(text[:4000])
            for ent in doc.ents:
                if ent.label_ == "PERSON" and ent.text.count(" ") <= 3 and len(ent.text) > 1:
                    return ent.text
        return self._regex_name(text)

    @staticmethod
    def _regex_name(text: str) -> str:
        # Heuristic: first 2-4 capitalized tokens in the header block (first lines).
        lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
        for ln in lines[:6]:
            tokens = ln.split()
            if 1 <= len(tokens) <= 4 and all(t[:1].isupper() for t in tokens if t):
                if _EMAIL.search(ln) or _URL.search(ln):
                    continue
                return " ".join(tokens)
        return ""

    def organizations(self, text: str) -> list[str]:
        out: list[str] = []
        if self._nlp is not None:
            doc = self._nlp(text[:8000])
            for ent in doc.ents:
                if ent.label_ == "ORG":
                    out.append(ent.text)
        return out[:50]