import sys
import re

content = open("app/ai/mock_assessment.py").read()

# 1. Update MockQuestion schema
old_mq = """class MockQuestion(BaseModel):
    level: int
    category: str
    difficulty: str
    question: str
    target_skill: str | None = None
    target_requirement_id: str | None = None
    source_evidence_id: str | None = None
    rag_source_ids: list[str] = Field(default_factory=list)
    generation_reason: str | None = None
    expected_concepts: list[str] = Field(default_factory=list)
    evaluation_rubric: str | None = None"""

new_mq = """class MockOption(BaseModel):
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
    evaluation_rubric: str | None = None"""

content = content.replace(old_mq, new_mq)


# 2. Update _build_prompt
old_build_prompt = """    def _build_prompt(self, level: int, context_batch: list[dict[str, Any]], job_title: str) -> str:
        prompt = f\"\"\"SYSTEM INSTRUCTIONS:
You are generating Level {level} Mock Interview questions for a {job_title} role.
Generate exactly {len(context_batch)} questions.
Output ONLY valid JSON containing an array of objects under the key "questions".

CRITICAL RULES:
1. Do NOT hallucinate candidate experience. If candidate_status is MISSING, the question MUST NOT assume they know it (label it gap_validation).
2. ONLY use the provided RAG knowledge as domain reference, NOT as candidate evidence.
3. Provide expected concepts and an evaluation rubric.
4. IMPORTANT: Ensure every generated question is uniquely distinct from the others. Do not generate identical or highly similar questions, even if the contexts overlap.

CONTEXT BATCH:
\"\"\"
        for i, ctx in enumerate(context_batch):
            prompt += f\"\"\"
--- QUESTION {i+1} CONTEXT ---
Target Skill: {ctx['target_skill']}
Candidate Status: {ctx['candidate_status']}
Reason: {ctx['generation_reason']}
Candidate Evidence: {ctx['evidence_text']}
Retrieved Knowledge:
{ctx['rag_knowledge']}
\"\"\"
        
        prompt += \"\"\"
Respond ONLY with JSON using this schema:
{
    "questions": [
        {
            "question": "The question text",
            "difficulty": "medium",
            "expected_concepts": ["concept1", "concept2"],
            "evaluation_rubric": "What to look for in a good answer"
        }
    ]
}
\"\"\"
        return prompt"""

new_build_prompt = """    def _build_prompt(self, level: int, context_batch: list[dict[str, Any]], job_title: str) -> str:
        prompt = f\"\"\"SYSTEM INSTRUCTIONS:
You are generating Level {level} Multiple Choice questions (MCQ) for a {job_title} role.
Generate exactly {len(context_batch)} questions.
Output ONLY valid JSON containing an array of objects under the key "questions".

CRITICAL RULES:
1. Every question MUST be a multiple-choice question with exactly 4 options.
2. One option MUST be unambiguously correct.
3. Provide the 'correct_option_id' corresponding to the correct option.
4. Do NOT hallucinate candidate experience. If candidate_status is MISSING, the question MUST NOT assume they know it (label it gap_validation).
5. ONLY use the provided RAG knowledge as domain reference, NOT as candidate evidence.
6. Provide an explanation of why the correct option is right.
7. IMPORTANT: Ensure every generated question is uniquely distinct from the others.

CONTEXT BATCH:
\"\"\"
        for i, ctx in enumerate(context_batch):
            prompt += f\"\"\"
--- QUESTION {i+1} CONTEXT ---
Target Skill: {ctx['target_skill']}
Category: {ctx.get('category', 'Technical Fundamentals')}
Candidate Status: {ctx['candidate_status']}
Reason: {ctx['generation_reason']}
Candidate Evidence: {ctx['evidence_text']}
Retrieved Knowledge:
{ctx['rag_knowledge']}
\"\"\"
        
        prompt += \"\"\"
Respond ONLY with JSON using this schema:
{
    "questions": [
        {
            "question": "The question text",
            "difficulty": "medium",
            "options": [
                {"id": "a", "text": "Option A text"},
                {"id": "b", "text": "Option B text"},
                {"id": "c", "text": "Option C text"},
                {"id": "d", "text": "Option D text"}
            ],
            "correct_option_id": "c",
            "explanation": "Why option C is correct",
            "expected_concepts": ["concept1", "concept2"],
            "evaluation_rubric": "Optional"
        }
    ]
}
\"\"\"
        return prompt"""

content = content.replace(old_build_prompt, new_build_prompt)


# 3. Update generate_blueprint logic
old_generate_blueprint = """    def generate_blueprint(
        self,
        job_profile: Any,
        candidate_profile: Any,
        matches: list[Any],
        gaps: list[Any],
        total_questions: int = 10,
    ) -> list[AssessmentBlueprintItem]:
        \"\"\"Generate a deterministic blueprint of exactly total_questions.\"\"\"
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
                    category="Technical Fundamentals",
                    target_skill=req_name,
                    target_requirement_id=str(match.requirement_id),
                    candidate_status="MATCH",
                    source_evidence_id=None,
                    generation_reason=f"Applied knowledge for {req_name}",
                    rag_query=f"{req_name} applied scenarios and best practices"
                ))
                l2 -= 1
                continue
                
            # fill remaining L3
            if l3 > 0:
                blueprint.append(AssessmentBlueprintItem(
                    level=3,
                    category="Technical Fundamentals",
                    target_skill=req_name,
                    target_requirement_id=str(match.requirement_id),
                    candidate_status="MATCH",
                    source_evidence_id=None,
                    generation_reason=f"Advanced system design for {req_name}",
                    rag_query=f"{req_name} architecture and scaling"
                ))
                l3 -= 1
                continue
                
        # Fill any remaining L2/L3 with gaps if matches weren't enough
        for gap in gaps:
            if len(blueprint) >= total_questions: break
            
            req_name = "Unknown Requirement"
            for r in job_profile.requirements:
                if str(r.requirement_id) == str(gap.requirement_id):
                    req_name = r.name
                    break

            if l2 > 0:
                blueprint.append(AssessmentBlueprintItem(
                    level=2,
                    category="Technical Fundamentals",
                    target_skill=req_name,
                    target_requirement_id=str(gap.requirement_id),
                    candidate_status="MISSING",
                    source_evidence_id=None,
                    generation_reason=f"Applied gap validation for {req_name}",
                    rag_query=f"{req_name} best practices and common pitfalls"
                ))
                l2 -= 1
                continue

            if l3 > 0:
                blueprint.append(AssessmentBlueprintItem(
                    level=3,
                    category="Technical Fundamentals",
                    target_skill=req_name,
                    target_requirement_id=str(gap.requirement_id),
                    candidate_status="MISSING",
                    source_evidence_id=None,
                    generation_reason=f"Advanced gap validation for {req_name}",
                    rag_query=f"{req_name} advanced architecture"
                ))
                l3 -= 1
                continue
                
        return blueprint"""

new_generate_blueprint = """    def generate_blueprint(
        self,
        job_profile: Any,
        candidate_profile: Any,
        matches: list[Any],
        gaps: list[Any],
        total_questions: int = 10,
    ) -> list[AssessmentBlueprintItem]:
        \"\"\"Generate a deterministic blueprint of exactly total_questions.\"\"\"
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
            
        import itertools
        categories_l1 = itertools.cycle(["Technical Fundamentals", "Applied Technical", "Problem Solving"])
        categories_l2 = itertools.cycle(["Applied Technical", "Role-Specific", "Problem Solving", "Architecture/System Design"])
        categories_l3 = itertools.cycle(["Project/Experience", "Architecture/System Design", "Behavioral/Scenario", "Role-Specific"])
        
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
                    category=next(categories_l3),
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
                category=next(categories_l1),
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
                    category=next(categories_l1),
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
                    category=next(categories_l2),
                    target_skill=req_name,
                    target_requirement_id=str(match.requirement_id),
                    candidate_status="MATCH",
                    source_evidence_id=None,
                    generation_reason=f"Applied knowledge for {req_name}",
                    rag_query=f"{req_name} applied scenarios and best practices"
                ))
                l2 -= 1
                continue
                
            # fill remaining L3
            if l3 > 0:
                blueprint.append(AssessmentBlueprintItem(
                    level=3,
                    category=next(categories_l3),
                    target_skill=req_name,
                    target_requirement_id=str(match.requirement_id),
                    candidate_status="MATCH",
                    source_evidence_id=None,
                    generation_reason=f"Advanced system design for {req_name}",
                    rag_query=f"{req_name} architecture and scaling"
                ))
                l3 -= 1
                continue
                
        # Fill any remaining L2/L3 with gaps if matches weren't enough
        for gap in gaps:
            if len(blueprint) >= total_questions: break
            
            req_name = "Unknown Requirement"
            for r in job_profile.requirements:
                if str(r.requirement_id) == str(gap.requirement_id):
                    req_name = r.name
                    break

            if l2 > 0:
                blueprint.append(AssessmentBlueprintItem(
                    level=2,
                    category=next(categories_l2),
                    target_skill=req_name,
                    target_requirement_id=str(gap.requirement_id),
                    candidate_status="MISSING",
                    source_evidence_id=None,
                    generation_reason=f"Applied gap validation for {req_name}",
                    rag_query=f"{req_name} best practices and common pitfalls"
                ))
                l2 -= 1
                continue

            if l3 > 0:
                blueprint.append(AssessmentBlueprintItem(
                    level=3,
                    category=next(categories_l3),
                    target_skill=req_name,
                    target_requirement_id=str(gap.requirement_id),
                    candidate_status="MISSING",
                    source_evidence_id=None,
                    generation_reason=f"Advanced gap validation for {req_name}",
                    rag_query=f"{req_name} advanced architecture"
                ))
                l3 -= 1
                continue
                
        return blueprint"""

content = content.replace(old_generate_blueprint, new_generate_blueprint)

# 4. _parse_and_validate changes
old_parse = """                # Pydantic Validation via MockQuestion
                try:
                    mock_q = MockQuestion(
                        level=level,
                        category=cat,
                        difficulty=q.get("difficulty", "medium"),
                        question=q_text,
                        target_skill=ctx.get("target_skill"),
                        target_requirement_id=ctx.get("target_requirement_id"),
                        source_evidence_id=ctx.get("source_evidence_id"),
                        rag_source_ids=ctx.get("rag_source_ids", []),
                        generation_reason=ctx.get("generation_reason"),
                        expected_concepts=q.get("expected_concepts", []),
                        evaluation_rubric=rubric
                    )
                except Exception as e:
                    logger.warning(f"Question rejected (SCHEMA_INVALID): {e}")
                    continue

                existing_questions.append(q_text)
                
                q_dict = mock_q.model_dump()
                q_dict["source"] = "generated"
                results.append(q_dict)"""

new_parse = """                # Pydantic Validation via MockQuestion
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
                        evaluation_rubric=rubric
                    )
                    if len(mock_q.options) != 4:
                        logger.warning(f"Question rejected (SCHEMA_INVALID): exactly 4 options required")
                        continue
                    if not mock_q.correct_option_id:
                        logger.warning(f"Question rejected (SCHEMA_INVALID): correct_option_id missing")
                        continue
                    if mock_q.correct_option_id not in [o.id for o in mock_q.options]:
                        logger.warning(f"Question rejected (SCHEMA_INVALID): correct_option_id not in options")
                        continue
                except Exception as e:
                    logger.warning(f"Question rejected (SCHEMA_INVALID): {e}")
                    continue

                existing_questions.append(q_text)
                
                q_dict = mock_q.model_dump()
                q_dict["source"] = "generated"
                results.append(q_dict)"""

content = content.replace(old_parse, new_parse)

# 5. generate_assessment method retry loop
old_generate = """    def generate_assessment(self, job_profile: Any, candidate_profile: Any, matches: list[Any], gaps: list[Any], total_questions: int = 10) -> list[dict[str, Any]]:
        import time
        from datetime import datetime
        logger.info(f"[{datetime.now().isoformat()}] 4.1 Assessment generation logic START")
        t0 = time.time()
        
        blueprint = self.generate_blueprint(job_profile, candidate_profile, matches, gaps, total_questions)
        logger.info(f"[{datetime.now().isoformat()}] 4.2 Blueprint generated. Elapsed: {time.time()-t0:.2f}s")
        
        results: list[dict[str, Any]] = []
        existing_q_texts: list[str] = []
        
        # Group by level for batched generation
        for level in [1, 2, 3]:
            level_items = [b for b in blueprint if b.level == level]
            if not level_items:
                continue
                
            logger.info(f"[{datetime.now().isoformat()}] 5/6/7. Level {level} Qwen3 call START for {len(level_items)} questions")
            l_t0 = time.time()
            
            # Fetch RAG context for this batch
            context_batch = []
            for item in level_items:
                docs = self.retriever.search(item.rag_query, top_k=2)
                context_batch.append({
                    "target_skill": item.target_skill,
                    "category": item.category,
                    "target_requirement_id": item.target_requirement_id,
                    "candidate_status": item.candidate_status,
                    "generation_reason": item.generation_reason,
                    "source_evidence_id": item.source_evidence_id,
                    "evidence_text": "Candidate evidence for this skill." if item.source_evidence_id else "None",
                    "rag_knowledge": "\\n".join([d.text for d in docs]),
                    "rag_source_ids": [d.doc_id for d in docs]
                })
                
            prompt = self._build_prompt(level, context_batch, job_profile.title)
            
            try:
                response = self.llm.generate(prompt, task_profile="INTERVIEW")
                logger.info(f"[{datetime.now().isoformat()}] 5/6/7. Level {level} Qwen3 call END. Elapsed: {time.time()-l_t0:.2f}s. Response length: {len(response)}")
            except Exception as e:
                logger.error(f"[{datetime.now().isoformat()}] 5/6/7. Level {level} Qwen3 call FAILED. Elapsed: {time.time()-l_t0:.2f}s. Error: {e}")
                continue
                
            logger.info(f"[{datetime.now().isoformat()}] 8/9/10. Parse and Validate START")
            v_t0 = time.time()
            valid_qs = self._parse_and_validate(response, level, context_batch, existing_q_texts)
            results.extend(valid_qs)
            logger.info(f"[{datetime.now().isoformat()}] 8/9/10. Parse and Validate END. Elapsed: {time.time()-v_t0:.2f}s. Valid questions: {len(valid_qs)}")

        logger.info(f"[{datetime.now().isoformat()}] 12. Final return. Total elapsed: {time.time()-t0:.2f}s. Total valid questions: {len(results)}")
        return results"""

new_generate = """    def generate_assessment(self, job_profile: Any, candidate_profile: Any, matches: list[Any], gaps: list[Any], total_questions: int = 10) -> list[dict[str, Any]]:
        import time
        from datetime import datetime
        logger.info(f"[{datetime.now().isoformat()}] 4.1 Assessment generation logic START")
        t0 = time.time()
        
        blueprint = self.generate_blueprint(job_profile, candidate_profile, matches, gaps, total_questions)
        logger.info(f"[{datetime.now().isoformat()}] 4.2 Blueprint generated. Elapsed: {time.time()-t0:.2f}s")
        
        results: list[dict[str, Any]] = []
        existing_q_texts: list[str] = []
        
        MAX_RETRIES = 3
        
        # Group by level for batched generation
        for level in [1, 2, 3]:
            level_items = [b for b in blueprint if b.level == level]
            if not level_items:
                continue
                
            retries = 0
            while len(level_items) > 0 and retries < MAX_RETRIES:
                logger.info(f"[{datetime.now().isoformat()}] 5/6/7. Level {level} Qwen3 call START for {len(level_items)} questions (Retry {retries})")
                l_t0 = time.time()
                
                # Fetch RAG context for this batch
                context_batch = []
                for item in level_items:
                    docs = self.retriever.search(item.rag_query, top_k=2)
                    context_batch.append({
                        "target_skill": item.target_skill,
                        "category": item.category,
                        "target_requirement_id": item.target_requirement_id,
                        "candidate_status": item.candidate_status,
                        "generation_reason": item.generation_reason,
                        "source_evidence_id": item.source_evidence_id,
                        "evidence_text": "Candidate evidence for this skill." if item.source_evidence_id else "None",
                        "rag_knowledge": "\\n".join([d.text for d in docs]),
                        "rag_source_ids": [d.doc_id for d in docs]
                    })
                    
                prompt = self._build_prompt(level, context_batch, job_profile.title)
                
                try:
                    response = self.llm.generate(prompt, task_profile="INTERVIEW")
                    logger.info(f"[{datetime.now().isoformat()}] 5/6/7. Level {level} Qwen3 call END. Elapsed: {time.time()-l_t0:.2f}s. Response length: {len(response)}")
                except Exception as e:
                    logger.error(f"[{datetime.now().isoformat()}] 5/6/7. Level {level} Qwen3 call FAILED. Elapsed: {time.time()-l_t0:.2f}s. Error: {e}")
                    retries += 1
                    continue
                    
                logger.info(f"[{datetime.now().isoformat()}] 8/9/10. Parse and Validate START")
                v_t0 = time.time()
                valid_qs = self._parse_and_validate(response, level, context_batch, existing_q_texts)
                
                results.extend(valid_qs)
                
                # We simply drop the number of successful items from level_items.
                # E.g. if we needed 4, and got 3, we drop 3 from level_items and try again for 1.
                level_items = level_items[len(valid_qs):]
                
                logger.info(f"[{datetime.now().isoformat()}] 8/9/10. Parse and Validate END. Elapsed: {time.time()-v_t0:.2f}s. Valid questions: {len(valid_qs)}")
                retries += 1

        logger.info(f"[{datetime.now().isoformat()}] 12. Final return. Total elapsed: {time.time()-t0:.2f}s. Total valid questions: {len(results)}")
        return results"""

content = content.replace(old_generate, new_generate)
open("app/ai/mock_assessment.py", "w").write(content)
