from typing import ClassVar


class SectionExtractor:
    """Extracts common resume sections dynamically without assuming fixed order."""

    COMMON_SECTIONS: ClassVar[dict[str, list[str]]] = {
        "summary": ["summary", "objective", "profile", "professional summary", "career objective"],
        "skills": ["skills", "technical skills", "core competencies", "technologies", "expertise"],
        "experience": ["experience", "work experience", "employment history", "professional experience", "work history"],
        "education": ["education", "academic background", "academic history"],
        "projects": ["projects", "personal projects", "open source projects", "academic projects"],
        "certifications": ["certifications", "licenses", "certificates"],
        "achievements": ["achievements", "awards", "honors"],
        "publications": ["publications", "presentations"],
        "internships": ["internships", "internship experience"]
    }

    def extract_sections(self, text: str) -> dict[str, str]:
        lines = text.split('\n')
        sections: dict[str, list[str]] = {}
        current_section = "uncategorized"
        sections[current_section] = []

        for line in lines:
            stripped = line.strip()
            if not stripped:
                sections[current_section].append(line)
                continue

            cleaned_line = stripped.lower().rstrip(':')
            
            # Heuristics for a section header:
            # 1. Matches a known keyword
            # 2. Is all caps, short (<= 5 words)
            
            is_header = False
            detected_category = None

            # 1. Check known keywords
            for category, aliases in self.COMMON_SECTIONS.items():
                if cleaned_line in aliases:
                    is_header = True
                    detected_category = category
                    break
            
            # 2. Check uppercase pattern
            if not is_header and stripped.isupper() and 0 < len(stripped.split()) <= 5:
                is_header = True
                detected_category = cleaned_line

            if is_header:
                current_section = detected_category or cleaned_line
                if current_section not in sections:
                    sections[current_section] = []
                # Don't add the header line itself to the content to keep it clean, 
                # or maybe just continue
                continue
                
            sections[current_section].append(line)

        # Clean up empty sections and join lines
        return {
            k: "\n".join(v).strip() 
            for k, v in sections.items() 
            if "\n".join(v).strip()
        }

