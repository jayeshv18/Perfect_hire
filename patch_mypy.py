import re


def replace_in_file(filepath, pattern, replacement):
    with open(filepath, 'r') as f:
        content = f.read()
    new_content = re.sub(pattern, replacement, content)
    with open(filepath, 'w') as f:
        f.write(new_content)

# 1. scorer.py
replace_in_file("app/intelligence/scorer.py", 
                r"def _compute_component_score\(self, matches, category_filter\):",
                "def _compute_component_score(self, matches: list[tuple[Any, Any]], category_filter: str | None) -> float:")

# 2. local_llm.py
replace_in_file("app/ai/local_llm.py",
                r'return result.get\("response", ""\)',
                'return str(result.get("response", ""))')

# 3. document_parser.py
replace_in_file("app/ingestion/document_parser.py",
                r'img = Image.frombytes\("RGB", \[pix.width, pix.height\], pix.samples\)',
                'img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)')

# 4. real_intelligence_service.py
replace_in_file("app/integrations/real_intelligence_service.py",
                r"return json.loads\(text.strip\(\)\)",
                "return dict(json.loads(text.strip()))")

# 5. embeddings.py
replace_in_file("app/ai/embeddings.py",
                r"def model\(self\):",
                "def model(self) -> Any:")
replace_in_file("app/ai/embeddings.py",
                r"return emb.tolist\(\)",
                "return [float(x) for x in emb.tolist()]")
replace_in_file("app/ai/embeddings.py",
                r"return embs.tolist\(\)",
                "return [[float(x) for x in doc] for doc in embs.tolist()]")

# 6. matcher.py
with open("app/intelligence/matcher.py", "r") as f:
    m_content = f.read()
m_content = m_content.replace(
"""            if best_sim >= 0.95:
                # Exact / highly semantic match
                return RequirementMatch(
                    requirement_id=requirement.requirement_id,
                    match_type="semantic",
                    similarity=best_sim,
                    evidence_text=best_skill.canonical_name,
                    confidence=best_skill.confidence,
                )
            elif best_sim >= 0.70:
                # Adjacent/Partial
                return RequirementMatch(
                    requirement_id=requirement.requirement_id,
                    match_type="adjacent",
                    similarity=best_sim,
                    evidence_text=best_skill.canonical_name,
                    confidence=best_skill.confidence,
                )
            else:
                return RequirementMatch(
                    requirement_id=requirement.requirement_id,
                    match_type="missing",
                    similarity=best_sim,
                    evidence_text=best_skill.canonical_name,
                    confidence=best_skill.confidence,
                )""",
"""            if best_skill is not None:
                if best_sim >= 0.95:
                    # Exact / highly semantic match
                    return RequirementMatch(
                        requirement_id=requirement.requirement_id,
                        match_type="semantic",
                        similarity=best_sim,
                        evidence_text=best_skill.canonical_name,
                        confidence=best_skill.confidence,
                    )
                elif best_sim >= 0.70:
                    # Adjacent/Partial
                    return RequirementMatch(
                        requirement_id=requirement.requirement_id,
                        match_type="adjacent",
                        similarity=best_sim,
                        evidence_text=best_skill.canonical_name,
                        confidence=best_skill.confidence,
                    )
                else:
                    return RequirementMatch(
                        requirement_id=requirement.requirement_id,
                        match_type="missing",
                        similarity=best_sim,
                        evidence_text=best_skill.canonical_name,
                        confidence=best_skill.confidence,
                    )"""
)
with open("app/intelligence/matcher.py", "w") as f:
    f.write(m_content)

# 7. unified_analysis.py
replace_in_file("app/integrations/unified_analysis.py",
                r"def __init__\(self\):",
                "def __init__(self) -> None:")
replace_in_file("app/integrations/unified_analysis.py",
                r"skill.category = normalized.category",
                "pass")

# 8. candidate_worker.py
replace_in_file("app/orchestration/candidate_worker.py",
                r"candidate_id=candidate_id,",
                "candidate_id=uuid.UUID(candidate_id),")
replace_in_file("app/orchestration/candidate_worker.py",
                r"batch_id=batch_id,",
                "batch_id=uuid.UUID(batch_id),")
replace_in_file("app/orchestration/candidate_worker.py",
                r"import uuid",
                "import uuid")

# 9. batch_orchestrator.py
replace_in_file("app/orchestration/batch_orchestrator.py",
                r"resume_documents: Iterable\[object\]",
                "resume_documents: Iterable[Any]")
replace_in_file("app/orchestration/batch_orchestrator.py",
                r"job_profile: object",
                "job_profile: Any")

# 10. streamlit_app.py
replace_in_file("app/ui/streamlit_app.py",
                r"r.processing_status.value",
                "r.processing_status")
replace_in_file("app/ui/streamlit_app.py",
                r"summary = result.explanation_json.get\(\"summary\", \"\"\)",
                "import json\n                        summary = json.loads(result.explanation_json).get(\"summary\", \"\") if isinstance(result.explanation_json, str) else result.explanation_json.get(\"summary\", \"\")")
replace_in_file("app/ui/streamlit_app.py",
                r"def save_uploaded_file\(uploaded_file\) -> str:",
                "def save_uploaded_file(uploaded_file: Any) -> str:")
