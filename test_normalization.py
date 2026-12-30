def normalize_skill_name(name: str) -> str:
    tech_formatting = {
        "python": "Python",
        "c++": "C++",
        "java": "Java",
        "react": "React",
        "fastapi": "FastAPI",
        "postgresql": "PostgreSQL",
        "docker": "Docker",
        "kubernetes": "Kubernetes",
        "aws": "AWS",
        "git": "Git",
        "sql": "SQL",
        "javascript": "JavaScript",
        "typescript": "TypeScript",
        "node.js": "Node.js"
    }
    name_lower = name.lower()
    import re
    for tech, formatted in tech_formatting.items():
        if re.search(rf"\b{re.escape(tech)}\b", name_lower):
            return formatted
    return name.strip()

print(normalize_skill_name("Strong proficiency in Python"))
print(normalize_skill_name("Deep expertise in PostgreSQL"))
print(normalize_skill_name("Extensive experience working with AWS cloud services"))
