# SafeSphere — Resume ↔ Job Description Compatibility Platform

Evidence-graph–driven, batch-first analysis engine. Deterministic 0–100
compatibility scoring with hard-requirement gates, counterfactual capability
simulation, grounded mock interviews, batch aggregation, ranking, persistence,
and a Streamlit UI.

## Quick start

```bash
pip install -r requirements.txt        # core deps (pdf/docx/ocr extras optional)
python -m pytest tests -q              # 41 tests
streamlit run app/ui/streamlit_app.py  # UI
```

Minimum viable extras (all CPU-friendly):

```bash
pip install pytesseract                # scanned-PDF OCR fallback
# sentence-transformers (model all-MiniLM-L6-v2) is auto-loaded when present;
# otherwise scoring falls back to hybrid lexical similarity.
```

## Person 1 — Document & Candidate Intelligence (Phase 1)

```python
from app.public_api import parse_resume, parse_job

candidate = parse_resume("resume.pdf")   # -> CandidateProfile
job       = parse_job("job.pdf")         # -> JobProfile
```

- **Resume ingestion:** PDF, DOCX, TXT. `.doc` is rejected with a clear message
  (deliberately deferred).
- **Basic OCR:** normal PDFs use pypdf text extraction; scanned PDFs fall back
  to OCR when pytesseract is installed.
- **Resume sections:** Candidate, Education, Experience, Projects, Skills,
  Certifications — detected via shared heading segmentation.
- **JD extraction:** title, mandatory/preferred requirements, experience,
  education, responsibilities, domain, skills.
- **Skill normalization:** `ReactJS`/`React.js` → `React`, `amazon web
  services` → `AWS`, while preserving distinctness
  `Docker ≠ Kubernetes`, `React ≠ Angular`, `Python ≠ Java` (invariant-tested).
- **Evidence extraction:** every skill claim carries
  `{"skill", "source_section", "evidence", "confidence", …}`.

## Architecture

`raw → profile → evidence graph → match → score → eligible → summary/interview`

- `app/ingestion` — parsers, OCR, preprocessing, sectioning
- `app/resume` / `app/job` — profile builders
- `app/skills` — taxonomy, normalization invariants
- `app/nlp` — embeddings, NER, optional LLM client (off by default)
- `app/matching` — requirement matching → evidence-graph edges
- `app/evidence` — graph, builder, traceability
- `app/scoring` — evidence-weighted score, hard gates, explainability
- `app/gaps` — evidence-level-based gap engine
- `app/counterfactual` — hypothetical simulation + min-change optimizer
- `app/eligibility` — threshold + hard-gate decision
- `app/interview` — evidence-grounded mock interview (eligible only)
- `app/aggregation` / `app/ranking` — batch intelligence + ranking
- `app/orchestration` — state machine, pipeline, batch runner, DI container
- `app/storage` — SQLite history
- `app/observability` — structured JSONL events + stage timings
- `app/controllers` — upload validation, ZIP safety, batch execution
- `app/ui` — Streamlit

## Key policies (config in `configs/`)

- Eligibility threshold: **60**. Hard gates: mandatory requirements in
  `hard_gate_categories` (CERTIFICATION) or flagged `critical` fail a candidate
  regardless of score.
- Weights: skill .30, experience .20, responsibility .15, semantic .12,
  domain .08, education .05, certification .05, preferred .05.
- LLM/NLP can annotate; **scores and eligibility are computed by pure-Python
  code only**. LLM output never sets them (structural control-flow separation),
  and resume text is treated as untrusted data delimited at prompt boundaries.
- ZIP intake is defended: extension allow-list, decompression-ratio limit,
  path-traversal checks, nested-archive ban, member count cap.

## Tests

`tests/` covers normalization invariants, scoring determinism, eligibility/hard
gates, counterfactual isolation, ZIP safety, prompt injection, fault isolation,
full batch flow + persistence round-trip, and the public API contract.