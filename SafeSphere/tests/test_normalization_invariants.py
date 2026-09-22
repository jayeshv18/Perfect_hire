"""Normalization invariants — distinct techno families must never collapse."""

from app.skills.normalizer import SkillNormalizer
from app.skills.ontology import SkillOntology

NORMALIZER = SkillNormalizer(SkillOntology())


def test_distinct_invariants_hold():
    import app.skills.taxonomy_data as td

    for a, b in td.DISTINCT_INVARIANTS:
        na, nb = NORMALIZER.normalize(a), NORMALIZER.normalize(b)
        assert na != nb, f"{a} and {b} collapsed"
        assert na.lower() == a.lower() and nb.lower() == b.lower()


def test_alias_lookup_exact():
    assert NORMALIZER.normalize("python3") == "Python"
    assert NORMALIZER.normalize("k8s") == "Kubernetes"
    assert NORMALIZER.normalize("golang") == "Go"
    assert NORMALIZER.normalize("postgres") == "PostgreSQL"


def test_fuzzy_does_not_collapse_distinct_skills():
    # "Java" (language) must never fuzzy-match "JavaScript"; both are recognized exactly.
    assert NORMALIZER.normalize("Java") == "Java"
    assert NORMALIZER.normalize("JavaScript") == "JavaScript"
    assert NORMALIZER.normalize("Python") == "Python"
    assert NORMALIZER.normalize("Java") != NORMALIZER.normalize("Python")


def test_match_text_finds_skills_in_sentences():
    skills = NORMALIZER.match_text("Built ETL pipelines in Python and used PostgreSQL for storage.")
    assert "Python" in skills
    assert "PostgreSQL" in skills


def test_word_boundaries_prevent_partial_matches():
    # "javascript" should not trigger "java"
    skills = NORMALIZER.match_text("I write javascript every day")
    assert "JavaScript" in skills
    assert "Java" not in skills


def test_standalone_headings_detected():
    from app.ingestion.preprocess import detect_heading

    assert detect_heading("EXPERIENCE") == "experience"
    assert detect_heading("Education") == "education"
    assert detect_heading("MANDATORY:") == "jd_mandatory"
    assert detect_heading("PREFERRED") == "jd_preferred"