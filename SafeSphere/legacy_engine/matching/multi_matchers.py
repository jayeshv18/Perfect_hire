"""Multi-dimensional matching: experience, education, responsibility, domain, certs.

Each matcher returns a normalized 0-100 component score plus a classification
and a short explanation used in explainability.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.matching.semantic_matcher import SemanticMatcher
from app.models.candidate import CandidateProfile
from app.models.job import JobProfile


@dataclass
class DimensionScore:
    score: float  # 0-100
    classification: str
    explanation: str = ""
    detail: dict = None  # type: ignore


class ExperienceMatcher:
    def score(self, profile: CandidateProfile, job: JobProfile) -> DimensionScore:
        req = job.required_experience
        min_years = req.min_years or 0.0
        if min_years <= 0:
            return DimensionScore(100.0, "NOT_APPLICABLE", "Job description does not state a minimum experience requirement")

        total = profile.total_duration_years
        relevant = self._relevant_years(profile, job)
        ratio = min(1.0, relevant / min_years) if min_years else 0.0
        if relevant >= min_years:
            score, classification = 100.0, "FULL"
        elif ratio >= 0.7:
            score, classification = round(75 + 25 * (ratio - 0.7) / 0.3, 1), "PARTIAL"
        elif ratio >= 0.4:
            score, classification = round(45 + 30 * (ratio - 0.4) / 0.3, 1), "BELOW"
        else:
            score, classification = round(40 * ratio, 1), "BELOW"
        explanation = (
            f"Requires {min_years:g}+ years; candidate has {total:.1f} total years "
            f"({relevant:.1f} relevant to the role); ratio = {ratio:.0%}."
        )
        return DimensionScore(score, classification, explanation, {"relevant_years": round(relevant, 2), "total_years": round(total, 2)})

    @staticmethod
    def _relevant_years(profile: CandidateProfile, job: JobProfile) -> float:
        if not profile.experience:
            return 0.0
        domain_terms = set(
            (job.required_experience.domain + " " + job.domain).lower().replace(",", " ").replace(";", " ").split()
        )
        total = 0.0
        for exp in profile.experience:
            text = " ".join([exp.domain, exp.title, " ".join(exp.responsibilities)[:300]]).lower()
            relevance = 1.0 if any(t in text for t in domain_terms if len(t) > 2) else 0.6
            total += exp.duration_years * relevance
        return total


class EducationMatcher:
    def score(self, profile: CandidateProfile, job: JobProfile) -> DimensionScore:
        reqs = [r for r in job.education_requirements if r.required]
        if not reqs:
            return DimensionScore(100.0, "NOT_APPLICABLE", "No education requirement in the job description")

        candidate_education = " ".join(
            f"{e.degree} {e.field}".lower() for e in profile.education
        )
        best = 0
        found_any = False
        matched = False
        for r in reqs:
            found_any = True
            deg = _degree_level(r.degree)
            if not deg:
                continue
            candidate_levels = [_degree_level(e.degree) for e in profile.education if e.degree]
            level_ok = any(_level_at_least(cand, deg) for cand in candidate_levels)
            field_ok = not r.field or r.field.lower()[:3] in candidate_education
            if level_ok and field_ok:
                matched = True
                best = 100
            elif level_ok:
                best = max(best, 70)
        if matched:
            return DimensionScore(100.0, "FULL MATCH", f"Meets required education ({len(reqs)} requirement(s))")
        if best >= 70:
            return DimensionScore(70.0, "PARTIAL MATCH", "Degree level met; field not explicitly matched")
        return DimensionScore(0.0, "MISSING", "Required education level/field not present")


class ResponsibilityMatcher:
    def __init__(self, semantic: SemanticMatcher | None = None) -> None:
        self.semantic = semantic or SemanticMatcher()

    def score(self, profile: CandidateProfile, job: JobProfile) -> DimensionScore:
        jd_duties = job.responsibilities
        if not jd_duties:
            return DimensionScore(100.0, "NOT_APPLICABLE", "No responsibilities listed in the JD")

        candidate_bullets: list[str] = []
        for exp in profile.experience:
            candidate_bullets += [r for r in exp.responsibilities if len(r.split()) >= 4]
        for proj in profile.projects:
            if proj.description and len(proj.description.split()) >= 4:
                candidate_bullets.append(proj.description)
        if not candidate_bullets:
            return DimensionScore(0.0, "NO_EVIDENCE", "No responsibility bullets extracted from the resume")

        duties_covered = []
        for duty in jd_duties:
            best = max(self.semantic.score(duty, bullet) for bullet in candidate_bullets)
            duties_covered.append(best)
        if not duties_covered:
            return DimensionScore(0.0, "NO_EVIDENCE", "")
        score = round(sum(duties_covered) / len(duties_covered) * 100.0, 1)
        return DimensionScore(
            score, "ALIGNED" if score >= 70 else "PARTIAL",
            f"Mean semantic alignment over {len(jd_duties)} JD responsibilities",
            {"per_requirement": [round(s, 3) for s in duties_covered]},
        )


class DomainMatcher:
    def score(self, profile: CandidateProfile, job: JobProfile) -> DimensionScore:
        jd_domains = _token_set(job.domain)
        candidate_domains = _token_set(" ".join(profile.domains))
        jd_skills_domain = _token_set(" ".join(job.skills[:60]))
        combined_candidate = candidate_domains | _token_set(" ".join(profile.canonical_skill_set()))

        if not jd_domains:
            return DimensionScore(100.0, "NOT_APPLICABLE", "No domain stated in the JD")

        hit = jd_domains & combined_candidate
        if hit:
            return DimensionScore(100.0, "FULL", f"Domain overlap: {', '.join(sorted(hit))[:100]}")
        near = jd_domains & jd_skills_domain
        if near:
            return DimensionScore(60.0, "ADJACENT", f"Adjacent domain signal: {', '.join(sorted(near))[:80]}")
        return DimensionScore(0.0, "NONE", "No domain overlap detected")


class CertificationMatcher:
    def score(self, profile: CandidateProfile, job: JobProfile) -> DimensionScore:
        cert_reqs = [r for r in job.mandatory_requirements if r.category.value == "CERTIFICATION"]
        prefs = [r for r in job.preferred_requirements if r.category.value == "CERTIFICATION"]
        if not cert_reqs and not prefs:
            return DimensionScore(100.0, "NOT_APPLICABLE", "No certification requirements")

        held = " ".join((c.name + " " + c.issuer) for c in profile.certifications).lower()
        # broaden held set with aliases of the cert names
        covered = 0
        missing = []
        for r in cert_reqs:
            if self._covered(r.name, held):
                covered += 1
            else:
                missing.append(r.name)
        cert_score = round(100.0 * covered / len(cert_reqs), 1) if cert_reqs else 100.0
        explanation = f"Required certs covered: {covered}/{len(cert_reqs)}. Missing: {', '.join(missing) or 'none'}."
        return DimensionScore(cert_score, "FULL" if cert_score >= 100 else "PARTIAL", explanation)

    @staticmethod
    def _covered(needle: str, held: str) -> bool:
        key = needle.lower().replace("certified", "").strip() or needle.lower()
        return key[:5] in held if len(key) > 5 else key in held


def _degree_level(degree: str) -> int:
    d = degree.lower()
    if "ph.d" in d or "phd" in d or "doctorate" in d:
        return 4
    if "master" in d or "m.s" in d or "m.sc" in d or "m.tech" in d or "mba" in d or "ms " in d:
        return 3
    if "bachelor" in d or "b.s" in d or "b.tech" in d or "b.sc" in d or "bca" in d or "b.e" in d:
        return 2
    if "diploma" in d or "associate" in d:
        return 1
    return 0


def _level_at_least(cand: int, req: int) -> bool:
    return cand > 0 and cand >= req


def _token_set(text: str) -> set[str]:
    out = set()
    for word in text.lower().replace(",", " ").replace(";", " ").replace("/", " ").split():
        if len(word) > 2:
            out.add(word)
    return out