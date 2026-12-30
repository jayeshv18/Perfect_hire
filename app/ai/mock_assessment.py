import json
import logging
from typing import Any

from pydantic import BaseModel, Field

from app.ai.embeddings import EmbeddingService
from app.ai.local_llm import LocalLLMService
from app.knowledge_base.retriever import Retriever

logger = logging.getLogger(__name__)

class MockOption(BaseModel):
    id: str
    text: str

class MockQuestion(BaseModel):
    level: int
    category: str
    difficulty: str
    question: str
    options: list[MockOption]
    correct_option_id: str
    explanation: str | None = None
    target_skill: str | None = None
    target_requirement_id: str | None = None
    source_evidence_id: str | None = None
    rag_source_ids: list[str] = Field(default_factory=list)
    generation_reason: str | None = None
    expected_concepts: list[str] = Field(default_factory=list)
    evaluation_rubric: str | None = None

class AssessmentBlueprintItem(BaseModel):
    level: int
    category: str
    target_skill: str | None = None
    target_requirement_id: str | None = None
    candidate_status: str
    source_evidence_id: str | None = None
    generation_reason: str
    rag_query: str

class MockAssessmentEngine:
    def __init__(self) -> None:
        import time
        from datetime import datetime
        logger.info(f"[{datetime.now().isoformat()}] 4. Embedding model initialization START")
        t0 = time.time()
        self.llm = LocalLLMService()
        self.retriever = Retriever()
        self.embedder = EmbeddingService()
        self.duplicate_threshold = 0.85
        logger.info(f"[{datetime.now().isoformat()}] 4. Embedding model initialization END. Elapsed: {time.time()-t0:.2f}s")

    def generate_blueprint(
        self,
        job_profile: Any,
        candidate_profile: Any,
        matches: list[Any],
        gaps: list[Any],
        total_questions: int = 10,
    ) -> list[AssessmentBlueprintItem]:
        """Generate a deterministic blueprint of exactly total_questions."""
        blueprint: list[AssessmentBlueprintItem] = []
        if total_questions == 5:
            l1, l2, l3 = 2, 2, 1
        elif total_questions == 15:
            l1, l2, l3 = 5, 5, 5
        elif total_questions == 20:
            l1, l2, l3 = 6, 8, 6
        else: # default 10
            l1, l2, l3 = 3, 4, 3
            total_questions = 10
        
        # 1. Level 3 (Advanced): prioritize candidate-specific evidence
        for match in matches:
            if len(blueprint) >= total_questions: break
            if l3 == 0: break
            
            # Find requirement name
            req_name = "Unknown Requirement"
            for r in job_profile.requirements:
                if str(r.requirement_id) == str(match.requirement_id):
                    req_name = r.name
                    break
            
            # Find evidence in candidate profile
            evidence_id = None
            if hasattr(candidate_profile, 'skills'):
                for skill in candidate_profile.skills:
                    if skill.canonical_name.lower() == req_name.lower() and skill.evidence:
                        evidence_id = str(skill.evidence[0].evidence_id)
                        break
                        
            if evidence_id:
                blueprint.append(AssessmentBlueprintItem(
                    level=3,
                    category="Project/Experience",
                    target_skill=req_name,
                    target_requirement_id=str(match.requirement_id),
                    candidate_status="STRONG_MATCH",
                    source_evidence_id=evidence_id,
                    generation_reason=f"Candidate specific evidence exists for {req_name}",
                    rag_query=f"{req_name} advanced architecture and deployment"
                ))
                l3 -= 1

        # 2. Level 1 (Fundamentals): prioritize missing gaps + some matched skills
        for gap in gaps:
            if len(blueprint) >= total_questions: break
            if l1 == 0: break
            
            req_name = "Unknown Requirement"
            for r in job_profile.requirements:
                if str(r.requirement_id) == str(gap.requirement_id):
                    req_name = r.name
                    break

            blueprint.append(AssessmentBlueprintItem(
                level=1,
                category="Technical Fundamentals",
                target_skill=req_name,
                target_requirement_id=str(gap.requirement_id),
                candidate_status="MISSING",
                source_evidence_id=None,
                generation_reason=f"Gap validation for {req_name}",
                rag_query=f"{req_name} fundamentals and basic concepts"
            ))
            l1 -= 1

        # 3. Fill remaining with matches
        for match in matches:
            if len(blueprint) >= total_questions: break
            
            req_name = "Unknown Requirement"
            for r in job_profile.requirements:
                if str(r.requirement_id) == str(match.requirement_id):
                    req_name = r.name
                    break

            # fill remaining L1
            if l1 > 0:
                blueprint.append(AssessmentBlueprintItem(
                    level=1,
                    category="Technical Fundamentals",
                    target_skill=req_name,
                    target_requirement_id=str(match.requirement_id),
                    candidate_status="MATCH",
                    source_evidence_id=None,
                    generation_reason=f"Required fundamentals for {req_name}",
                    rag_query=f"{req_name} fundamentals"
                ))
                l1 -= 1
                continue
            
            # fill L2
            if l2 > 0:
                blueprint.append(AssessmentBlueprintItem(
                    level=2,
                    category="Applied Technical",
                    target_skill=req_name,
                    target_requirement_id=str(match.requirement_id),
                    candidate_status="MATCH",
                    source_evidence_id=None,
                    generation_reason=f"Applied technical scenario for {req_name}",
                    rag_query=f"{req_name} debugging, practical application and scenarios"
                ))
                l2 -= 1
                continue
                
            # fill remaining L3
            if l3 > 0:
                blueprint.append(AssessmentBlueprintItem(
                    level=3,
                    category="Architecture/System Design",
                    target_skill=req_name,
                    target_requirement_id=str(match.requirement_id),
                    candidate_status="MATCH",
                    source_evidence_id=None,
                    generation_reason=f"Advanced system design for {req_name}",
                    rag_query=f"{req_name} architecture, scaling, trade-offs"
                ))
                l3 -= 1

        # Fill any leftovers (if we didn't have enough matches/gaps to hit 10)
        # We will just duplicate the first requirement to ensure we hit total_questions
        while len(blueprint) < total_questions:
            target = matches[0] if matches else None
            req_name = "General Engineering"
            req_id = None
            if target:
                req_id = str(target.requirement_id)
                for r in job_profile.requirements:
                    if str(r.requirement_id) == req_id:
                        req_name = r.name
                        break
            
            lvl = 1 if l1 > 0 else (2 if l2 > 0 else 3)
            cat = "Technical Fundamentals" if lvl == 1 else ("Problem Solving" if lvl == 2 else "Behavioral/Scenario")
            blueprint.append(AssessmentBlueprintItem(
                level=lvl,
                category=cat,
                target_skill=req_name,
                target_requirement_id=req_id,
                candidate_status="MATCH",
                source_evidence_id=None,
                generation_reason="Padding blueprint to meet question count",
                rag_query=f"{req_name} technical concepts"
            ))
            if l1 > 0: l1 -= 1
            elif l2 > 0: l2 -= 1
            else: l3 -= 1

        return blueprint

    # RAG query variation suffixes per level, indexed by retry attempt
    _RETRY_RAG_SUFFIXES: list[str] = [
        "use cases and error handling",
        "advanced patterns, pitfalls and best practices",
        "edge cases, debugging and performance optimization",
    ]

    def generate_assessment(
        self,
        job_profile: Any,
        candidate_profile: Any,
        matches: list[Any],
        gaps: list[Any],
        total_questions: int = 10
    ) -> list[dict[str, Any]]:
        """Generate exactly total_questions MCQs respecting per-level distribution.

        The method drives a per-level retry loop:
        - On each retry we calculate the *deficit* (target - accepted so far).
        - We request ``max(deficit, 1)`` questions but inflate by 2× on retry
          attempts so that expected future rejections are already budgeted for.
        - The RAG query is varied per retry with a different semantic suffix so
          FAISS returns different document chunks → the LLM receives new context
          → less likely to reproduce identical question text.
        - All accepted question texts are injected into every subsequent prompt
          so the LLM has an explicit negative list.
        - If after *max_retries* attempts a level is still short, we abort and
          the caller must mark the set as GENERATION_FAILED.

        Returns the full question list only when all levels hit their targets.
        Returns a short list (fewer than total_questions) if targets cannot be
        met — callers MUST check len(result) == total_questions.
        """
        import time
        from datetime import datetime

        blueprint = self.generate_blueprint(job_profile, candidate_profile, matches, gaps, total_questions)

        # Shared across all levels: texts of every accepted question.
        # Passed into _build_prompt to give the LLM an explicit negative list
        # and into _parse_and_validate for embedding-based dedup.
        all_accepted_texts: list[str] = []

        generated_questions: list[dict[str, Any]] = []

        # Group by level preserving blueprint order
        level_groups: dict[int, list[AssessmentBlueprintItem]] = {1: [], 2: [], 3: []}
        for item in blueprint:
            level_groups[item.level].append(item)

        for lvl in (1, 2, 3):
            items = level_groups[lvl]
            if not items:
                continue

            target_count = len(items)
            accepted_for_level: list[dict[str, Any]] = []
            max_retries = 4  # 1 initial + 3 retry passes

            for attempt in range(max_retries):
                deficit = target_count - len(accepted_for_level)
                if deficit <= 0:
                    break

                # On retry (attempt > 0), request 2× the deficit to budget for
                # further rejections; also vary the RAG query.
                ask_count = deficit * 2 if attempt > 0 else deficit
                suffix = self._RETRY_RAG_SUFFIXES[min(attempt, len(self._RETRY_RAG_SUFFIXES) - 1)]

                # Select blueprint items that still need to be filled.
                # Cycle through all items if we need more than available.
                base_items = items[-deficit:] if attempt > 0 else items
                # Repeat to fill ask_count if inflated
                request_items: list[AssessmentBlueprintItem] = []
                while len(request_items) < ask_count:
                    request_items.extend(base_items)
                request_items = request_items[:ask_count]

                # Build RAG context for this batch
                batch_context: list[dict[str, Any]] = []
                logger.info(
                    f"[{datetime.now().isoformat()}] FAISS retrieval START "
                    f"Level {lvl} attempt {attempt} (asking {ask_count}, deficit {deficit})"
                )
                t_faiss = time.time()
                for item in request_items:
                    # Vary the query on retries
                    rag_query = item.rag_query if attempt == 0 else f"{item.rag_query} {suffix}"
                    rag_results = self.retriever.retrieve(rag_query, top_k=2)
                    rag_text = "\n".join([f"[{r['chunk_id']}] {r['text']}" for r in rag_results])
                    rag_ids = [r["chunk_id"] for r in rag_results]

                    evidence_text = "No candidate specific evidence provided."
                    if item.source_evidence_id and hasattr(candidate_profile, "skills"):
                        for skill in candidate_profile.skills:
                            for e in getattr(skill, "evidence", []):
                                if str(e.evidence_id) == item.source_evidence_id:
                                    evidence_text = e.text
                                    break

                    batch_context.append({
                        "target_skill": item.target_skill,
                        "target_requirement_id": item.target_requirement_id,
                        "candidate_status": item.candidate_status,
                        "generation_reason": item.generation_reason,
                        "evidence_text": evidence_text,
                        "source_evidence_id": item.source_evidence_id,
                        "rag_knowledge": rag_text,
                        "rag_source_ids": rag_ids,
                        "category": item.category,
                    })
                logger.info(
                    f"[{datetime.now().isoformat()}] FAISS retrieval END Level {lvl}. "
                    f"Elapsed: {time.time()-t_faiss:.2f}s"
                )

                # Build prompt — pass all accepted texts so far as negative list
                prompt = self._build_prompt(
                    lvl, batch_context, job_profile.title,
                    existing_questions=all_accepted_texts,
                    attempt=attempt,
                )

                logger.info(
                    f"[{datetime.now().isoformat()}] LLM call START Level {lvl} "
                    f"attempt {attempt} (ask={ask_count})"
                )
                t_llm = time.time()
                try:
                    response_text = self.llm.provider.generate(
                        prompt=prompt,
                        task_profile="INTERVIEW",
                        format="json",
                        num_predict=3000,
                    )
                    logger.info(
                        f"[{datetime.now().isoformat()}] LLM call END Level {lvl} "
                        f"attempt {attempt}. Elapsed: {time.time()-t_llm:.2f}s, "
                        f"len={len(response_text)}"
                    )
                except Exception as exc:
                    logger.error(
                        f"[{datetime.now().isoformat()}] LLM call FAILED Level {lvl} "
                        f"attempt {attempt} after {time.time()-t_llm:.2f}s: {exc}"
                    )
                    raise

                # Validate; all_accepted_texts is updated in-place by _parse_and_validate
                new_qs = self._parse_and_validate(
                    response_text, lvl, batch_context, all_accepted_texts
                )
                # Only take as many as we still need
                still_need = target_count - len(accepted_for_level)
                accepted_for_level.extend(new_qs[:still_need])

                logger.info(
                    f"Level {lvl} attempt {attempt}: accepted {len(new_qs)} new, "
                    f"total {len(accepted_for_level)}/{target_count}"
                )

            if len(accepted_for_level) < target_count:
                logger.error(
                    f"Level {lvl} target {target_count} NOT MET after {max_retries} "
                    f"attempts; accepted only {len(accepted_for_level)}. "
                    "Returning short list — caller must mark GENERATION_FAILED."
                )

            generated_questions.extend(accepted_for_level)

        return generated_questions

    def _build_prompt(
        self,
        level: int,
        context_batch: list[dict[str, Any]],
        job_title: str,
        existing_questions: list[str] | None = None,
        attempt: int = 0,
    ) -> str:
        retry_note = (
            f"\n[RETRY ATTEMPT {attempt}] The previous generation produced questions that were "
            "rejected as duplicates or invalid. You MUST produce ENTIRELY NEW questions that "
            "test DIFFERENT aspects of the same skills.\n"
            if attempt > 0 else ""
        )

        prompt = (
            f"SYSTEM INSTRUCTIONS:{retry_note}\n"
            f"You are generating Level {level} Multiple Choice questions (MCQ) for a {job_title} role.\n"
            f"Generate exactly {len(context_batch)} questions.\n"
            "Output ONLY valid JSON containing an array of objects under the key \"questions\".\n"
            "\nCRITICAL RULES:\n"
            "1. Every question MUST be a multiple-choice question with exactly 4 options.\n"
            "2. Exactly ONE option must be unambiguously correct.\n"
            "3. Provide the 'correct_option_id' matching the id of that correct option.\n"
            "4. Do NOT hallucinate candidate experience. "
            "If candidate_status is MISSING do not assume the candidate knows the topic.\n"
            "5. ONLY use the provided RAG knowledge as domain reference.\n"
            "6. Provide a clear explanation of why the correct option is right.\n"
            "7. Every question in your response must be UNIQUE and test a DIFFERENT concept.\n"
        )

        if existing_questions:
            prompt += (
                f"\nALREADY ACCEPTED QUESTIONS ({len(existing_questions)} total) — "
                "DO NOT generate any question that is the same as or semantically similar "
                "to ANY of the following:\n"
            )
            for idx, eq in enumerate(existing_questions, 1):
                prompt += f"  {idx}. {eq}\n"
            prompt += "\n"

        prompt += "CONTEXT BATCH:\n"
        for i, ctx in enumerate(context_batch):
            prompt += (
                f"\n--- QUESTION {i+1} CONTEXT ---\n"
                f"Target Skill: {ctx['target_skill']}\n"
                f"Category: {ctx.get('category', 'Technical Fundamentals')}\n"
                f"Candidate Status: {ctx['candidate_status']}\n"
                f"Reason: {ctx['generation_reason']}\n"
                f"Candidate Evidence: {ctx['evidence_text']}\n"
                f"Retrieved Knowledge:\n{ctx['rag_knowledge']}\n"
            )

        prompt += """
Respond ONLY with valid JSON using this exact schema:
{
    "questions": [
        {
            "question": "The full question text ending with a question mark?",
            "difficulty": "easy|medium|hard",
            "options": [
                {"id": "a", "text": "Option A text"},
                {"id": "b", "text": "Option B text"},
                {"id": "c", "text": "Option C text"},
                {"id": "d", "text": "Option D text"}
            ],
            "correct_option_id": "b",
            "explanation": "Explanation of why option b is correct.",
            "expected_concepts": ["concept1", "concept2"],
            "evaluation_rubric": "Optional rubric"
        }
    ]
}
"""
        return prompt

    def _parse_and_validate(
        self,
        response_text: str,
        level: int,
        context_batch: list[dict[str, Any]],
        existing_questions: list[str],
    ) -> list[dict[str, Any]]:
        """Parse LLM response and validate each question.

        Accepted question texts are appended to *existing_questions* in-place so
        the NEXT question (within the same batch) can dedup against them.
        The caller must slice the returned list to the actual deficit and should
        NOT remove entries from existing_questions — it is purely additive.
        """
        results: list[dict[str, Any]] = []
        try:
            data = self._extract_json(response_text)
            qs = data.get("questions", [])

            for i, q in enumerate(qs):
                # Map each LLM question to the corresponding context entry
                # (context_batch may be larger than qs if LLM returned fewer)
                ctx = context_batch[i] if i < len(context_batch) else context_batch[-1]

                q_text = q.get("question", "").strip()
                if not q_text or len(q_text) < 10:
                    logger.warning(f"Question rejected (TOO_SHORT): {q_text[:50]}")
                    continue

                # Duplicate check against ALL previously accepted texts
                if self._is_duplicate(q_text, existing_questions):
                    logger.warning(f"Question rejected (DUPLICATE): {q_text[:60]}")
                    continue

                # Answer leakage
                rubric = q.get("evaluation_rubric", "") or ""
                if rubric and len(rubric) > 15 and rubric.lower() in q_text.lower():
                    logger.warning(f"Question rejected (ANSWER_LEAKAGE): {q_text[:50]}")
                    continue

                cat = ctx.get("category", "Technical Fundamentals")

                # Hallucinated experience
                if cat == "Project/Experience" and not ctx.get("source_evidence_id"):
                    logger.warning(f"Question rejected (HALLUCINATED_EXPERIENCE): {q_text[:50]}")
                    continue

                # RAG grounding
                if not ctx.get("rag_source_ids"):
                    logger.warning(f"Question rejected (MISSING_RAG_SOURCES): {q_text[:50]}")
                    continue

                # Pydantic schema validation
                try:
                    mock_q = MockQuestion(
                        level=level,
                        category=cat,
                        difficulty=q.get("difficulty", "medium"),
                        question=q_text,
                        options=q.get("options", []),
                        correct_option_id=q.get("correct_option_id", ""),
                        explanation=q.get("explanation", ""),
                        target_skill=ctx.get("target_skill"),
                        target_requirement_id=ctx.get("target_requirement_id"),
                        source_evidence_id=ctx.get("source_evidence_id"),
                        rag_source_ids=ctx.get("rag_source_ids", []),
                        generation_reason=ctx.get("generation_reason"),
                        expected_concepts=q.get("expected_concepts", []),
                        evaluation_rubric=rubric,
                    )
                    if len(mock_q.options) != 4:
                        logger.warning("Question rejected (SCHEMA_INVALID): need exactly 4 options")
                        continue
                    if not mock_q.correct_option_id:
                        logger.warning("Question rejected (SCHEMA_INVALID): correct_option_id missing")
                        continue
                    if mock_q.correct_option_id not in [o.id for o in mock_q.options]:
                        logger.warning("Question rejected (SCHEMA_INVALID): correct_option_id not in options")
                        continue
                except Exception as exc:
                    logger.warning(f"Question rejected (SCHEMA_INVALID): {exc}")
                    continue

                # Accept — register text immediately so later questions in this
                # batch don't duplicate it.
                existing_questions.append(q_text)
                q_dict = mock_q.model_dump()
                q_dict["source"] = "generated"
                results.append(q_dict)

        except Exception as exc:  # noqa: BLE001
            logger.error(f"Failed to parse/validate LLM response: {exc}")

        return results

    def _is_duplicate(self, text: str, existing: list[str]) -> bool:
        if not existing:
            return False
            
        import time
        from datetime import datetime
        logger.info(f"[{datetime.now().isoformat()}] 10. Duplicate detection embeddings START for {len(existing)} existing")
        t0 = time.time()
        for ex in existing:
            sim = self.embedder.similarity(text, ex)
            if sim >= self.duplicate_threshold:
                logger.info(f"[{datetime.now().isoformat()}] 10. Duplicate detection embeddings END (DUP FOUND). Elapsed: {time.time()-t0:.2f}s")
                return True
        logger.info(f"[{datetime.now().isoformat()}] 10. Duplicate detection embeddings END (NO DUP). Elapsed: {time.time()-t0:.2f}s")
        return False

    def _extract_json(self, text: str) -> dict[str, Any]:
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        text = text.removesuffix("```")
        return dict(json.loads(text.strip()))
