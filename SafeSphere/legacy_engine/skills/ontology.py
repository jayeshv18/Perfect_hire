"""Skill ontology: lookups, relationships, category assignments."""

from __future__ import annotations

from app.skills import taxonomy_data as td


class SkillOntology:
    """Versioned, deterministic skill knowledge base."""

    def __init__(self) -> None:
        self.canonicals: set[str] = set(td.CANONICALS)
        self.categories: dict[str, str] = dict(td.CATEGORIES)
        self.related: dict[str, list[str]] = {k: list(v) for k, v in td.RELATED.items()}

        alias_lookup: dict[str, str] = {}
        for canonical, aliases in td.ALIASES.items():
            alias_lookup[canonical.lower()] = canonical
            for alias in aliases:
                alias_lookup[alias.strip().lower()] = canonical
        self.alias_lookup: dict[str, str] = alias_lookup

        # alias keys sorted longest-first for greedy longest-match lookup
        self._alias_keys_sorted: list[str] = sorted(alias_lookup, key=len, reverse=True)

    def category(self, canonical: str) -> str:
        return self.categories.get(canonical, "OTHER")

    def related_skills(self, canonical: str) -> list[str]:
        return self.related.get(canonical, [])

    def is_related_to(self, a: str, b: str) -> bool:
        return b in self.related_skills(a) or a in self.related_skills(b)

    def exists(self, canonical: str) -> bool:
        return canonical in self.canonicals

    def all_canonicals(self) -> list[str]:
        return sorted(self.canonicals)

    def aliases_for(self, canonical: str) -> list[str]:
        """Return the declared alias strings for a canonical skill name."""
        key = self.alias_lookup.get(canonical.lower(), canonical)
        return list(td.ALIASES.get(key, []))