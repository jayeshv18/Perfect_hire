
# Perfect Hire
### AI-Powered Resume–Job Compatibility & Recruitment Intelligence Platform

<p align="center">
  <strong>Transforming recruitment through intelligent candidate matching, evidence-backed evaluation, and automated assessments.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Status-In%20Development-orange?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Python-3.11-blue?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/AI-NLP%20%7C%20ML-purple?style=for-the-badge" />
  <img src="https://img.shields.io/badge/LLM-Qwen3%204B-green?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Interface-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" />
</p>

---

## Overview

**Perfect Hire** is an AI-assisted recruitment intelligence platform designed to streamline candidate screening, evaluate job compatibility, and support data-driven hiring decisions.

Traditional recruitment processes often involve manually reviewing large volumes of resumes, comparing qualifications, identifying relevant technical skills, and determining whether candidates satisfy specific job requirements.

Perfect Hire aims to automate this process through a structured, multi-stage evaluation pipeline.

HR teams can create job profiles containing required skills, qualifications, experience levels, domain knowledge, and other relevant competencies. Candidate resumes are subsequently processed, transformed into structured profiles, and evaluated against the requirements of the corresponding job.

Instead of relying exclusively on keyword matching or a single similarity score, the platform aims to establish relationships between job requirements and candidate evidence, producing explainable compatibility assessments.

Candidates are then segmented, ranked, and selectively directed toward job-specific mock assessments.

The final output is an organized candidate evaluation report that helps HR teams identify and review the strongest applicants.

### Core Philosophy

> Recruitment should be driven by demonstrated competency and relevant evidence, not merely by matching words on a resume.

---

## System Workflow

```mermaid
flowchart TD
    A[HR Creates Job Profile] --> B[Job Requirement Processing]

    C[Applicants Submit Resumes] --> D[Resume Ingestion]
    D --> E[Information Extraction]

    B --> F[Job Profile Representation]
    E --> G[Candidate Profile Representation]

    F --> H[Compatibility Engine]
    G --> H

    H --> I[Multi-Dimensional Evaluation]
    I --> J[Evidence Mapping & Graph Construction]

    J --> K[Candidate Segmentation]
    K --> L[Eligibility Assessment]

    L --> M[Conditional Mock Assessment]
    M --> N[Candidate Evaluation]

    N --> O[Final Ranking]
    O --> P[PDF Report Generation]

    P --> Q[HR Review & Selection]
```

---

## Key Features

### 1. Job Profile Management

Provides HR teams with a structured environment to define recruitment requirements.

Job profiles can include:

- Job title and description.
- Required technical skills.
- Preferred and mandatory qualifications.
- Minimum experience requirements.
- Domain-specific knowledge.
- Relevant tools and technologies.
- Core competencies.
- Role-specific expectations.

The structured job profile becomes the reference for subsequent candidate evaluations.

### 2. Resume Ingestion & Information Extraction

Processes applicant resumes and transforms unstructured resume information into structured candidate representations.

Potential extraction categories include:

| Category | Extracted Information |
|---|---|
| Personal & Professional | Candidate profile and professional summary |
| Education | Degrees, institutions and qualifications |
| Technical Skills | Programming languages, frameworks and tools |
| Experience | Work history, responsibilities and duration |
| Projects | Project descriptions and demonstrated competencies |
| Certifications | Professional certifications and credentials |
| Domain Knowledge | Industry and specialization-related experience |

The extracted information serves as the foundation for compatibility analysis.

### 3. Multi-Dimensional Compatibility Engine

Evaluates the relationship between candidate profiles and job requirements.

Rather than treating resume–job compatibility as simple keyword overlap, the system is designed around multiple evaluation dimensions.

| Evaluation Dimension | Purpose |
|---|---|
| Technical Skills | Measures alignment with required technical competencies |
| Qualifications | Evaluates educational and certification requirements |
| Experience | Examines relevant professional experience |
| Domain Knowledge | Identifies relevant specialization and industry knowledge |
| Project Relevance | Evaluates demonstrated practical experience |
| Competency Alignment | Assesses the relationship between demonstrated abilities and role expectations |

The matching engine produces structured compatibility results that can be inspected and interpreted.

**Important:** Compatibility scoring and eligibility decisions are handled by dedicated evaluation logic rather than delegated to an LLM.

### 4. Evidence Mapping & Compatibility Graph

One of the central components of Perfect Hire is its evidence-oriented evaluation approach.

The system aims to establish explicit relationships between job requirements and information extracted from candidate resumes.

For example:

```text
JOB REQUIREMENT
      |
      +---- Required: C Programming
      |          |
      |          +---- Candidate Evidence
      |                    |
      |                    +---- Project Experience
      |                    +---- Professional Experience
      |                    +---- Relevant Skills
      |
      +---- Required: Operating Systems
      |          |
      |          +---- Candidate Evidence
      |
      +---- Required: Cybersecurity
                 |
                 +---- Candidate Evidence
```

The resulting mappings support:

- Requirement-to-evidence traceability.
- Identification of satisfied requirements.
- Detection of missing competencies.
- Identification of partially satisfied requirements.
- Explainable compatibility assessments.
- Candidate-to-job relationship analysis.

This allows HR teams to understand not only how compatible a candidate appears to be, but also why.

### 5. Candidate Segmentation & Ranking

Following compatibility analysis, candidates are organized into evaluation categories.

The segmentation process considers the configured job requirements and the resulting compatibility evidence.

Possible categories include:

- Strongly aligned candidates.
- Partially aligned candidates.
- Candidates requiring further evaluation.
- Candidates who do not satisfy mandatory requirements.

Candidates are subsequently ranked using the defined evaluation criteria.

Ranking should not be interpreted as an automatic hiring decision. It is intended to support HR review and prioritization.

### 6. Conditional Mock Interview & Assessment Engine

Perfect Hire includes a job-specific mock assessment component designed to evaluate candidates beyond their resumes.

Instead of generating generic interview questions, the system uses information from:

- Candidate profiles.
- Job descriptions.
- Compatibility results.
- Identified strengths and missing competencies.
- Retrieved interview knowledge.

The objective is to generate relevant assessment questions based on the actual requirements of the position.

#### Local LLM Integration

The MVP is designed to use a locally hosted instruct model rather than training a language model from scratch.

**Recommended model: Qwen3 4B**

| Configuration | Selection |
|---|---|
| Model | Qwen3 4B |
| Runtime | Ollama |
| Model tag | `qwen3:4b` |
| Quantization | Q4_K_M |
| Retrieval embeddings | `sentence-transformers/all-MiniLM-L6-v2` |

#### Mock Interview Pipeline

```mermaid
flowchart TD
    A[Candidate Profile] --> C[Interview Topic Extraction]
    B[Job Profile] --> C
    D[Evidence Graph] --> C

    C --> E[Relevant Topic Identification]
    E --> F[Knowledge Retrieval]
    F --> G[Prompt Construction]

    G --> H[Local Qwen3 4B]
    H --> I[Structured Question Generation]

    I --> J[Question Validation]
    J --> K[Interview Set]
```

The language model is responsible for generating grounded interview content.

It is not responsible for determining candidate compatibility or independently making hiring eligibility decisions.

### 7. Automated Reporting & PDF Export

The platform consolidates candidate evaluation results into structured reports for HR teams.

The reporting layer is designed to include:

- Job profile information.
- Candidate identification.
- Overall compatibility results.
- Dimension-wise evaluation.
- Evidence-backed competency mappings.
- Identified skill gaps.
- Assessment results, when available.
- Final candidate ranking.

The objective is to provide HR teams with a consolidated view of the recruitment pipeline.

---

## System Architecture

Perfect Hire follows a modular architecture that separates user interaction, application orchestration, evaluation logic, and persistence.

```mermaid
flowchart TB
    UI[Streamlit User Interface]

    subgraph APPLICATION["Application Layer"]
        CTRL[Application Controller]
        ORCH[Batch Orchestrator]
        WORKER[Candidate Worker]
    end

    subgraph ENGINES["Processing & Intelligence"]
        NLP[Resume NLP & Extraction]
        MATCH[Compatibility Engine]
        GRAPH[Evidence Graph Engine]
        INTERVIEW[Mock Interview Engine]
    end

    subgraph SERVICES["Platform Services"]
        STORE[Persistence Service]
        REPORT[Reporting & Export]
        AUDIT[Audit Logging]
    end

    subgraph INFRA["Infrastructure"]
        DB[(SQLAlchemy Database)]
        LLM[Ollama / Qwen3 4B]
        EMB[Sentence Transformers]
    end

    UI --> CTRL
    CTRL --> ORCH
    ORCH --> WORKER

    WORKER --> NLP
    NLP --> MATCH
    MATCH --> GRAPH
    GRAPH --> INTERVIEW

    INTERVIEW --> LLM
    INTERVIEW --> EMB

    CTRL --> STORE
    ORCH --> AUDIT
    GRAPH --> REPORT

    STORE --> DB
    REPORT --> DB
```

### Architectural Responsibilities

| Layer | Responsibility |
|---|---|
| Presentation | Streamlit interface and HR interaction |
| Application | Workflow coordination and application logic |
| Orchestration | Batch processing and candidate evaluation |
| NLP | Resume extraction and structured representation |
| Matching | Multi-dimensional compatibility evaluation |
| Graph | Evidence relationships and competency mappings |
| Interview | Retrieval-grounded assessment generation |
| Persistence | Database operations and result storage |
| Reporting | Aggregation and PDF generation |
| Auditing | Evaluation traceability and activity records |

### Platform & Product Engine

The platform layer is designed to operate independently of the underlying NLP and matching implementations.

Its primary responsibilities include:

- Streamlit user interface.
- Application and controller logic.
- Batch orchestration.
- Candidate processing coordination.
- Persistence and result storage.
- Evaluation aggregation.
- Audit logging.
- Report generation and exports.

The NLP and compatibility engines integrate through stable domain models and application contracts.

This separation allows individual processing components to evolve without requiring major changes to the platform layer.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11 | Core application development |
| Streamlit | Interactive application interface |
| NLP | Resume information extraction |
| Machine Learning | Candidate representation and matching |
| Sentence Transformers | Semantic embeddings and retrieval |
| Qwen3 4B | Local mock interview generation |
| Ollama | Local LLM runtime |
| SQLAlchemy | Database abstraction and persistence |
| Pytest | Automated testing |
| Ruff | Linting and code quality |
| MyPy | Static type checking |

---

## Project Structure

The intended modular structure separates platform responsibilities from the intelligence engines.

```text
perfect-hire/
│
├── app/
│   ├── ui/
│   │   └── streamlit_app.py
│   │
│   ├── application/
│   │   ├── controller.py
│   │   └── workflows/
│   │
│   ├── orchestration/
│   │   ├── batch_orchestrator.py
│   │   └── candidate_worker.py
│   │
│   ├── engines/
│   │   ├── nlp/
│   │   ├── matching/
│   │   ├── evidence_graph/
│   │   └── interview/
│   │
│   ├── domain/
│   │   ├── models/
│   │   └── contracts/
│   │
│   ├── services/
│   │   ├── persistence/
│   │   ├── reporting/
│   │   └── audit/
│   │
│   └── infrastructure/
│       ├── database/
│       └── llm/
│
├── tests/
│
├── docs/
│
├── .env.example
├── pyproject.toml
└── README.md
```

*Note: This represents the intended architectural organization. Individual modules may be introduced incrementally during development.*

---

## Installation & Setup

### Prerequisites

- Python 3.11
- pip
- Git
- Ollama (for local mock interview generation)

### 1. Clone the repository

```bash
git clone <repository-url>
cd perfect-hire
```

### 2. Create a virtual environment

```bash
python3.11 -m venv .venv
```

Activate it:

**Linux / macOS**

```bash
source .venv/bin/activate
```

**Windows**

```powershell
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -e '.[dev]'
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Update the configuration according to your local environment.

### 5. Start the application

```bash
streamlit run app/ui/streamlit_app.py
```

### 6. Run automated tests

```bash
pytest
```

### 7. Run code quality checks

```bash
ruff check .
mypy app
```

---

## Local AI Environment

The mock interview component can be configured independently using Ollama.

### Install AI dependencies

```bash
pip install -e '.[ai]'
```

### Pull the model

```bash
ollama pull qwen3:4b
```

### Start the model

```bash
ollama run qwen3:4b
```

The application should communicate with Ollama through a dedicated `LLMProvider` interface.

This abstraction keeps the interview engine independent of a particular model runtime and makes future model replacement easier.

---

## Design Principles

Perfect Hire is being designed around the following principles:

**1. Modularity**

Each major processing component should have a well-defined responsibility and interface.

**2. Explainability**

Candidate evaluation should be supported by identifiable evidence and transparent scoring criteria.

**3. Separation of Intelligence and Decisions**

Language models assist with content generation, while deterministic evaluation components handle compatibility calculations.

**4. Scalability**

Batch orchestration and independent candidate workers allow the platform to process multiple applications systematically.

**5. Auditability**

Evaluation results and important processing activities should be traceable.

**6. Privacy**

Candidate information should be handled securely, with appropriate access controls and data-retention policies.

**7. Human-in-the-Loop Recruitment**

The platform assists recruiters; it does not replace human judgment or make unquestionable hiring decisions.

---

## Development Roadmap

- [x] Initial platform architecture and responsibility separation.
- [x] Definition of platform and product engine ownership.
- [ ] Complete application controller and workflow integration.
- [ ] Implement structured job profile management.
- [ ] Implement resume ingestion and extraction.
- [ ] Integrate multi-dimensional compatibility scoring.
- [ ] Develop evidence mapping and graph representation.
- [ ] Implement candidate segmentation and ranking.
- [ ] Integrate local LLM-based mock interview generation.
- [ ] Implement assessment evaluation.
- [ ] Complete database persistence and audit logging.
- [ ] Implement PDF reporting and exports.
- [ ] Add integration and end-to-end tests.
- [ ] Validate compatibility scoring and recruitment fairness.
- [ ] Prepare deployment-ready release.

---

## Project Vision

The long-term objective of Perfect Hire is to develop a structured recruitment intelligence ecosystem that connects job requirements, candidate capabilities, verifiable evidence, and assessment outcomes.

By combining NLP-based information extraction, explainable matching, evidence relationships, and retrieval-grounded interview generation, the platform aims to make candidate screening more systematic, transparent, and efficient.

**Perfect Hire — From Resume Screening to Evidence-Driven Recruitment.**

---

<p align="center">
  <strong>Perfect Hire Compatibility Platform</strong><br/>
  Intelligent Matching. Explainable Evaluation. Better Recruitment.
</p>
