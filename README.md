# Resume–Job Compatibility Platform

Production-oriented MVP for resume/JD matching, evidence-backed scoring, counterfactual analysis, and conditional mock interviews.

## Person 3 ownership

This repository currently starts the **Platform & Product Engine**:

- Streamlit UI
- Application/controller layer
- Batch orchestration
- Persistence
- Result storage
- Aggregation
- Audit logging
- Exports

The NLP/extraction and matching/scoring engines will plug in through stable models/contracts.

## Setup

### 1. Create environment

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e '.[dev]'
```

### 2. Configure environment

```bash
cp .env.example .env
```

### 3. Run the application

```bash
streamlit run app/ui/streamlit_app.py
```

### 4. Run tests

```bash
pytest
```

### 5. Lint / type-check

```bash
ruff check .
mypy app
```

## Architecture

```text
Streamlit UI
  -> Application Controller
  -> Batch Orchestrator
  -> Candidate Worker
  -> Platform Services
  -> Domain Contracts
  -> SQLAlchemy persistence
```


## Local AI / Mock Interview Environment

For the MVP, the mock-interview layer should **not** be trained from scratch. Use a small instruct model locally and ground generation with retrieved interview knowledge.

Recommended local model:

```text
Qwen3 4B
Ollama tag: qwen3:4b
Quantization: Q4_K_M
```

Ollama's Qwen3 4B package is about 2.5 GB and is Apache 2.0 licensed. The application can call Ollama locally while keeping the model behind a small `LLMProvider` interface.

Install the Python AI extras:

```bash
pip install -e '.[ai]'
```

Install/start Ollama separately and pull the model:

```bash
ollama pull qwen3:4b
ollama run qwen3:4b
```

For retrieval, use `sentence-transformers/all-MiniLM-L6-v2` for the MVP. It produces compact embeddings and is sufficient for a small curated interview knowledge base.

Recommended mock-interview pipeline:

```text
CandidateProfile + JobProfile + Evidence Graph
                    ↓
          Interview Topic Extraction
                    ↓
      Retrieve relevant knowledge snippets
                    ↓
             Prompt Qwen3 4B
                    ↓
       Structured JSON questions
                    ↓
             Question Validator
                    ↓
              InterviewSet
```

Do not use the LLM to calculate compatibility or eligibility. The LLM only generates grounded interview content.
