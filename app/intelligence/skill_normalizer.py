from dataclasses import dataclass
from typing import ClassVar


@dataclass
class NormalizedSkill:
    canonical_name: str
    category: str
    original_text: str

class SkillNormalizer:
    SKILL_MAP: ClassVar[dict[str, str]] = {
        "js": "JavaScript",
        "node": "Node.js",
        "node.js": "Node.js",
        "nodejs": "Node.js",
        "postgres": "PostgreSQL",
        "k8s": "Kubernetes",
        "aws": "AWS",
        "amazon web services": "AWS",
        "react": "React",
        "reactjs": "React",
        "react.js": "React",
        "ts": "TypeScript",
        "vue": "Vue.js",
        "vuejs": "Vue.js",
        "golang": "Go",
        "c++": "C++",
        "cpp": "C++",
        "c#": "C#",
        "csharp": "C#",
        "gcp": "Google Cloud",
        "google cloud platform": "Google Cloud",
        "ml": "Machine Learning",
        "ai": "Artificial Intelligence",
        "nlp": "Natural Language Processing",
        "cicd": "CI/CD",
        "ci/cd": "CI/CD",
        "tf": "Terraform",
    }
    
    CATEGORY_MAP: ClassVar[dict[str, str]] = {
        "JavaScript": "language",
        "Node.js": "framework",
        "PostgreSQL": "database",
        "Kubernetes": "cloud",
        "AWS": "cloud",
        "React": "framework",
        "TypeScript": "language",
        "Vue.js": "framework",
        "Go": "language",
        "Python": "language",
        "C++": "language",
        "C#": "language",
        "Google Cloud": "cloud",
        "Machine Learning": "concept",
        "Artificial Intelligence": "concept",
        "Natural Language Processing": "concept",
        "CI/CD": "tooling",
        "Terraform": "tooling",
        "Docker": "cloud",
        "SQL": "database",
        "FastAPI": "framework",
        "Pandas": "library",
        "REST APIs": "concept",
    }

    def normalize(self, raw_skill: str) -> NormalizedSkill:
        lower_skill = raw_skill.strip().lower()
        canonical_name = self.SKILL_MAP.get(lower_skill, raw_skill.strip())
        
        # If not explicitly mapped, preserve title case but try mapping back to Category
        if canonical_name.lower() == lower_skill and canonical_name not in self.CATEGORY_MAP:
            # We preserve common acronyms if they were capitalized by user,
            # else we just Title Case it if length > 3
            if canonical_name.islower() and len(canonical_name) <= 3:
                canonical_name = canonical_name.upper()
            elif canonical_name.islower():
                canonical_name = canonical_name.title()

        category = self.CATEGORY_MAP.get(canonical_name, "general")
        return NormalizedSkill(
            canonical_name=canonical_name,
            category=category,
            original_text=raw_skill.strip()
        )
