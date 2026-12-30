from fpdf import FPDF

# JD
jd = FPDF()
jd.add_page()
jd.set_font("Arial", size=12)
jd_text = """
Job Title: Senior Backend Software Engineer
Location: Remote

Responsibilities:
- Core responsibility: Architecting and scaling distributed systems for high-throughput microservices.
- Ensure 99.99% uptime for cloud infrastructure.
- Lead backend development and mentor junior engineers.

Requirements:
- 5 years of backend engineering experience in a professional setting.
- Bachelor's degree in Computer Science or a closely related field.
- Strong proficiency in Python.
- Deep expertise in PostgreSQL.
- Extensive experience working with AWS cloud services.

Preferred:
- Experience with Kubernetes.
"""
for line in jd_text.split('\n'):
    jd.cell(200, 10, txt=line, ln=True)
jd.output("tests/fixtures/demo_eligible_job.pdf")

# Resume
resume = FPDF()
resume.add_page()
resume.set_font("Arial", size=11)
resume_text = """
John Doe
Software Engineer | johndoe@example.com

Summary
Expert Senior Backend Software Engineer with exactly 5 years of backend engineering experience.
Highly proficient in Python, PostgreSQL, and AWS.
Proven track record of architecting and scaling distributed systems for mission-critical applications.
Possesses a Bachelor's degree in Computer Science. My 5 years of backend engineering experience has been heavily focused on Python, PostgreSQL, and AWS.

Education
Bachelor's degree in Computer Science
University of Technology, Graduated 2018
- Completed a 4-year Bachelor's degree in Computer Science with Honors.
- This Bachelor's degree in Computer Science provided the theoretical foundation for architecting and scaling distributed systems.

Skills
Languages: Python (Expert, 5 years), SQL
Databases: PostgreSQL (Expert, 5 years)
Cloud: AWS (Expert, 5 years)
Infrastructure: Kubernetes (Advanced, 3 years)
Other: Architecting and scaling distributed systems (5 years of backend engineering experience)

Professional Experience

Senior Backend Engineer | TechCorp
Jan 2021 - Present
- Core responsibility: Architecting and scaling distributed systems to support 10M+ daily active users.
- My 5 years of backend engineering experience is heavily rooted in architecting and scaling distributed systems.
- Wrote extensive microservices exclusively in Python (100,000+ lines of Python code).
- Designed, managed, and scaled immense PostgreSQL databases, optimizing PostgreSQL queries for speed.
- Entire infrastructure deployed natively on AWS (using AWS EC2, AWS S3, AWS RDS).
- Fully orchestrated and deployed all microservices to production using Kubernetes clusters.

Backend Engineer | DataSys
Jan 2019 - Jan 2021
- Achieved a cumulative total of 5 years of backend engineering experience across both roles.
- Dedicated these years to architecting and scaling distributed systems.
- Developed all backend application logic strictly in Python.
- Utilized PostgreSQL as the sole relational database, mastering PostgreSQL performance tuning.
- Migrated legacy servers to AWS cloud environments, mastering AWS architecture.
- Containerized workflows using Docker and managed deployments with Kubernetes.

Projects

CloudScaler Pipeline
- A comprehensive project demonstrating my Bachelor's degree in Computer Science and 5 years of backend engineering experience.
- Focused specifically on architecting and scaling distributed systems.
- Built 100% in Python, backed by PostgreSQL, hosted entirely on AWS, and orchestrated with Kubernetes.
"""
for line in resume_text.split('\n'):
    resume.cell(200, 10, txt=line, ln=True)
resume.output("tests/fixtures/demo_eligible_resume.pdf")
