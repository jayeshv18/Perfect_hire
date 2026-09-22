"""Skill normalization with strict false-positive prevention.

Rules:
  * Canonical/alias lookup is exact (case-insensitive), preferring longest alias.
  * Fuzzy matching is only allowed at a high threshold, so "Python" can never
    fuzzy-collapse into "Java" or "Python" into "JavaScript".
  * Technical distinctness is preserved: Docker != Kubernetes, React != Angular.
"""

from __future__ import annotations

import difflib
import re

from app.skills.ontology import SkillOntology

FUZZY_THRESHOLD = 0.86


def _canonical_has_special(canonical: str) -> bool:
    return not re.match(r"^[A-Za-z][A-Za-z0-9 ]*$", canonical)


class SkillNormalizer:
    def __init__(self, ontology: SkillOntology) -> None:
        self.ontology = ontology

    # -- main entry -----------------------------------------------------------
    def normalize(self, raw: str) -> str | None:
        """Return canonical skill name or None if not recognized."""
        if not raw:
            return None
        candidate = self._exact_lookup(raw)
        if candidate:
            return candidate
        candidate = self._substring_lookup(raw)
        if candidate:
            return candidate
        candidate = self._fuzzy_lookup(raw)
        return candidate

    def match_text(self, text: str) -> list[str]:
        """Find all canonical skills mentioned in free text (longest-match first)."""
        found: list[str] = []
        consumed: set[str] = set()
        lowered = text.lower()
        for key in self.ontology._alias_keys_sorted:
            if key in consumed or self.ontology.alias_lookup[key].lower() in consumed:
                continue
            if self._contains(lowered, key):
                canonical = self.ontology.alias_lookup[key]
                found.append(canonical)
                consumed.add(canonical.lower())
        for canonical in sorted(self.ontology.canonicals, key=len, reverse=True):
            if canonical.lower() in consumed:
                continue
            if self._contains(lowered, canonical.lower()):
                found.append(canonical)
        return found

    # -- lookup helpers -------------------------------------------------------
    def _exact_lookup(self, raw: str) -> str | None:
        key = raw.strip().lower()
        return self.ontology.alias_lookup.get(key)

    def _substring_lookup(self, raw: str) -> str | None:
        lowered = raw.lower()
        for key in self.ontology._alias_keys_sorted:
            if key == lowered:
                continue
            if self._contains(lowered, key):
                return self.ontology.alias_lookup[key]
        return None

    def _fuzzy_lookup(self, raw: str) -> str | None:
        key = raw.strip().lower()
        best, best_ratio = None, 0.0
        for canon in self.ontology.canonicals:
            if _canonical_has_special(canon):
                continue
            if abs(len(canon) - len(key)) > max(2, len(key)):
                continue
            ratio = difflib.SequenceMatcher(None, key, canon.lower()).ratio()
            if ratio > best_ratio:
                best, best_ratio = canon, ratio
        return best if best_ratio >= FUZZY_THRESHOLD else None

    def _contains(self, lowered_text: str, key: str) -> bool:
        if not key:
            return False
        if _canonical_has_special(key):
            start = 0
            while True:
                idx = lowered_text.find(key, start)
                if idx == -1:
                    return False
                before = lowered_text[idx - 1] if idx > 0 else ""
                after = lowered_text[idx + len(key)] if idx + len(key) < len(lowered_text) else ""
                if (not before or not before.isalnum()) and (not after or not after.isalnum()):
                    return True
                start = idx + 1
        return re.search(rf"(?<![A-Za-z0-9]){re.escape(key)}(?![A-Za-z0-9])", lowered_text) is not None

    # -- invariants -----------------------------------------------------------
    def check_invariants(self) -> bool:
        from app.skills import taxonomy_data as td

        for a, b in td.DISTINCT_INVARIANTS:
            na, nb = self.normalize(a), self.normalize(b)
            if na == nb:
                return False
        return True