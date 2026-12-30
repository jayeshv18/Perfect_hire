import pytest

from app.integrations.real_intelligence_service import RealIntelligenceService
from app.models.contracts import CandidateProfile

RICH_RESUME_TEXT = """
Jayesh Doe
jdoe@example.com
(555) 123-4567
San Francisco, CA

PROFESSIONAL EXPERIENCE
Senior Machine Learning Engineer | Acme AI Corp | San Francisco, CA | 2020 - Present
- Architected and deployed scalable machine learning models using PyTorch, TensorFlow, and scikit-learn.
- Built end-to-end MLOps pipelines with Docker, Kubernetes, and GitHub Actions, reducing deployment time by 40%.
- Led a cross-functional team of 5 data scientists to deliver a recommendation engine that increased user engagement by 25%.
- Managed large-scale data processing workflows using Apache Spark and AWS EMR processing terabytes of data daily.
- Integrated LLMs (OpenAI, Anthropic) for NLP tasks, improving document classification accuracy.

Data Scientist | DataWiz Inc | New York, NY | 2017 - 2020
- Developed predictive models for customer churn using XGBoost and LightGBM, achieving 92% accuracy.
- Created interactive dashboards using Tableau and Python (Streamlit/Dash) for executive reporting.
- Performed extensive feature engineering and A/B testing on various pricing models.
- Wrote complex SQL queries to extract insights from Snowflake and PostgreSQL databases.

Software Engineer | WebTech LLC | Austin, TX | 2015 - 2017
- Developed RESTful APIs using Django and FastAPI.
- Migrated legacy monolithic applications to microservices architecture using Docker and AWS ECS.
- Maintained CI/CD pipelines in Jenkins and optimized PostgreSQL query performance.

EDUCATION
Master of Science in Computer Science | Stanford University | 2013 - 2015
Bachelor of Science in Computer Engineering | University of Texas at Austin | 2009 - 2013

SKILLS
Programming Languages: Python, Java, C++, SQL, R, JavaScript, Bash
Machine Learning: PyTorch, TensorFlow, Keras, scikit-learn, XGBoost, LightGBM, HuggingFace, NLP, LLMs, LangChain
Data Engineering: Apache Spark, Hadoop, Kafka, Snowflake, Airflow, dbt
Cloud & DevOps: AWS (EC2, S3, SageMaker, EMR, Lambda), Docker, Kubernetes, Terraform, Jenkins, GitHub Actions
Databases: PostgreSQL, MySQL, MongoDB, Redis, Elasticsearch
Web Frameworks: Django, FastAPI, Flask, React

PROJECTS
Open Source Contributor - Scikit-Learn
- Contributed to the implementation of novel ensemble learning algorithms.
- Optimized core linear algebra routines for faster computation on sparse matrices.

Real-time Financial Fraud Detection System
- Built a streaming pipeline with Kafka and Spark Streaming to detect anomalous transactions in real-time.
- Deployed a highly available model serving API using FastAPI and Kubernetes capable of handling 5000+ requests per second.

CERTIFICATIONS
- AWS Certified Machine Learning – Specialty
- AWS Certified Solutions Architect – Associate
- Certified Kubernetes Administrator (CKA)
"""

@pytest.mark.integration
def test_real_rich_resume_extraction():
    service = RealIntelligenceService()
    
    # Write to temp file
    import tempfile
    from pathlib import Path
    
    with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".txt") as f:
        f.write(RICH_RESUME_TEXT)
        temp_path = f.name
        
    try:
        # Process the rich resume document
        profile = service.process_resume_document(Path(temp_path), source="test")
    finally:
        import os
        os.unlink(temp_path)
    
    # Assertions to ensure Pydantic validation passed and fields are populated
    assert isinstance(profile, CandidateProfile)
    assert profile.name is not None
    assert "Jayesh" in profile.name
    
    assert len(profile.skills) > 10
    
    skill_names = [s.canonical_name.lower() for s in profile.skills]
    assert "python" in skill_names
    assert "kubernetes" in skill_names
    
    assert len(profile.experience) >= 3, f"Experience extracted: {profile.experience}"
    assert len(profile.education) >= 2, f"Education extracted: {profile.education}"
    
    assert profile.structured_json is not None
    assert "name" in profile.structured_json

    # Print out extraction stats
    print(f"Metrics: {service.llm_service.provider.last_metrics}")
