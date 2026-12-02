from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.database.base import Base
from app.database.session import SessionLocal, engine
from app.models import (
    JobApplication,
    JobCatalogItem,
    LearningRoadmap,
    LearningTask,
    Resume,
    ResumeAnalysis,
    Skill,
    User,
    UserAISettings,
    UserProfile,
)

SAMPLE_JOB_CATALOG = [
    {
        "title": "Junior Data Analyst",
        "company": "Northstar Analytics (Sample)",
        "location": "Bengaluru, India",
        "work_mode": "Hybrid",
        "experience_level": "Fresher / Entry-Level",
        "salary_range": "6 - 9 LPA",
        "required_skills": ["Python", "SQL", "Excel", "Power BI", "Statistics", "Data Cleaning", "EDA"],
        "description": (
            "Analyze product and customer datasets using SQL and Python (Pandas, NumPy). "
            "Build executive Power BI dashboards, define KPIs, perform cohort and funnel analysis, "
            "and communicate actionable insights to product and operations stakeholders."
        ),
        "apply_url": "",
        "source": "Sample Benchmark Dataset (Not a live posting)",
        "is_sample_data": True,
    },
    {
        "title": "Associate AI / ML Engineer",
        "company": "VectorForge Labs (Sample)",
        "location": "Remote",
        "work_mode": "Remote",
        "experience_level": "Fresher / Entry-Level",
        "salary_range": "8 - 12 LPA",
        "required_skills": ["Python", "Machine Learning", "Scikit-learn", "FastAPI", "NLP", "SQL", "Git", "Docker"],
        "description": (
            "Develop and evaluate NLP and tabular ML pipelines using Python, Scikit-learn, and Hugging Face Transformers. "
            "Expose model inference endpoints with FastAPI, track experiments, and optimize semantic search embeddings."
        ),
        "apply_url": "",
        "source": "Sample Benchmark Dataset (Not a live posting)",
        "is_sample_data": True,
    },
    {
        "title": "Generative AI Engineer (Junior)",
        "company": "SynthMind Systems (Sample)",
        "location": "Hyderabad, India",
        "work_mode": "Hybrid",
        "experience_level": "1-3 Years",
        "salary_range": "10 - 15 LPA",
        "required_skills": ["Python", "LLMs", "RAG", "LangChain", "FastAPI", "Vector Databases", "Prompt Engineering", "Docker"],
        "description": (
            "Build Retrieval-Augmented Generation (RAG) workflows, structured LLM extraction pipelines, and evaluation harnesses. "
            "Integrate Gemini and OpenAI-compatible APIs with FastAPI backends and vector stores."
        ),
        "apply_url": "",
        "source": "Sample Benchmark Dataset (Not a live posting)",
        "is_sample_data": True,
    },
    {
        "title": "Python Backend Developer",
        "company": "CloudScale FinTech (Sample)",
        "location": "Pune, India",
        "work_mode": "On-site",
        "experience_level": "Fresher / Entry-Level",
        "salary_range": "6 - 10 LPA",
        "required_skills": ["Python", "FastAPI", "PostgreSQL", "SQLAlchemy", "REST APIs", "JWT", "Docker", "Pytest"],
        "description": (
            "Design clean, scalable REST APIs with FastAPI, Pydantic, and SQLAlchemy ORM. "
            "Write database migrations, unit and integration tests with Pytest, and deploy containerized services."
        ),
        "apply_url": "",
        "source": "Sample Benchmark Dataset (Not a live posting)",
        "is_sample_data": True,
    },
    {
        "title": "Business Intelligence Analyst",
        "company": "MetricPulse Commerce (Sample)",
        "location": "Mumbai, India",
        "work_mode": "Hybrid",
        "experience_level": "1-3 Years",
        "salary_range": "7 - 11 LPA",
        "required_skills": ["SQL", "Power BI", "Tableau", "Excel", "DAX", "Data Modeling", "A/B Testing"],
        "description": (
            "Translate business questions into SQL queries and automated BI dashboards. "
            "Own revenue, retention, and marketing attribution reporting with strong data modeling and storytelling."
        ),
        "apply_url": "",
        "source": "Sample Benchmark Dataset (Not a live posting)",
        "is_sample_data": True,
    },
    {
        "title": "Full-Stack AI Developer",
        "company": "ApexFlow Studio (Sample)",
        "location": "Remote",
        "work_mode": "Remote",
        "experience_level": "1-3 Years",
        "salary_range": "9 - 14 LPA",
        "required_skills": ["React", "TypeScript", "Tailwind CSS", "Python", "FastAPI", "PostgreSQL", "LLMs"],
        "description": (
            "Build modern SaaS interfaces in React, TypeScript, and Tailwind CSS backed by FastAPI and LLM APIs. "
            "Collaborate on streaming AI UX, analytics charts, and reliable API integrations."
        ),
        "apply_url": "",
        "source": "Sample Benchmark Dataset (Not a live posting)",
        "is_sample_data": True,
    },
    {
        "title": "Data Science Intern / Trainee",
        "company": "QuantLeap Research (Sample)",
        "location": "Bengaluru, India",
        "work_mode": "On-site",
        "experience_level": "Internship",
        "salary_range": "25k - 40k / month",
        "required_skills": ["Python", "Pandas", "NumPy", "Scikit-learn", "Statistics", "SQL", "Matplotlib"],
        "description": (
            "Support data scientists with exploratory data analysis, feature engineering, baseline classification/regression models, "
            "and clear evaluation notebooks."
        ),
        "apply_url": "",
        "source": "Sample Benchmark Dataset (Not a live posting)",
        "is_sample_data": True,
    },
    {
        "title": "Analytics Engineer",
        "company": "DataMesh Cloud (Sample)",
        "location": "Remote",
        "work_mode": "Remote",
        "experience_level": "1-3 Years",
        "salary_range": "11 - 16 LPA",
        "required_skills": ["SQL", "Python", "dbt", "PostgreSQL", "ETL", "Data Warehousing", "Git"],
        "description": (
            "Build modular SQL transformation pipelines, enforce data quality tests, and partner with analysts "
            "to maintain clean analytics-ready warehouse tables."
        ),
        "apply_url": "",
        "source": "Sample Benchmark Dataset (Not a live posting)",
        "is_sample_data": True,
    },
]


def seed_job_catalog(db: Session) -> None:
    if db.query(JobCatalogItem).count() == 0:
        for item in SAMPLE_JOB_CATALOG:
            db.add(JobCatalogItem(**item))
        db.commit()


def seed_demo_user(db: Session) -> None:
    demo_email = "demo@careercopilot.ai"
    existing = db.query(User).filter(User.email == demo_email).first()
    if existing:
        return

    demo_user = User(
        email=demo_email,
        full_name="Aarav Sharma (Demo)",
        hashed_password=hash_password("DemoPass123!"),
        role="user",
        is_active=True,
    )
    db.add(demo_user)
    db.flush()

    profile = UserProfile(
        user_id=demo_user.id,
        headline="Aspiring AI Engineer & Data Analyst | Python, SQL, FastAPI, ML",
        location="Bengaluru, India",
        experience_level="Fresher / Entry-Level",
        years_of_experience=0,
        education="B.Tech in Computer Science & Engineering (2026)",
        target_roles=["Data Analyst", "Associate AI Engineer", "Python Backend Developer"],
        career_interests=["Applied Machine Learning", "Generative AI", "Product Analytics"],
        preferred_locations=["Bengaluru", "Remote", "Pune"],
        expected_salary="7 - 11 LPA",
        work_preference="Hybrid",
        bio=(
            "Computer Science graduate passionate about turning raw datasets into clear decisions and "
            "building reliable FastAPI + LLM applications."
        ),
        linkedin_url="https://linkedin.com/in/demo-candidate",
        github_url="https://github.com/demo-candidate",
    )
    db.add(profile)
    db.add(UserAISettings(user_id=demo_user.id, preferred_provider="auto"))

    demo_skills = [
        ("Python", "Technical", "Advanced", "resume"),
        ("SQL", "Technical", "Intermediate", "resume"),
        ("Pandas", "Technical", "Intermediate", "resume"),
        ("Scikit-learn", "Technical", "Intermediate", "resume"),
        ("FastAPI", "Technical", "Intermediate", "resume"),
        ("Excel", "Tool", "Intermediate", "resume"),
        ("Git", "Tool", "Intermediate", "resume"),
        ("Problem Solving", "Soft", "Advanced", "manual"),
    ]
    for name, cat, prof, src in demo_skills:
        db.add(Skill(user_id=demo_user.id, name=name, category=cat, proficiency=prof, source=src))

    sample_resume_text = (
        "Aarav Sharma\n"
        "Bengaluru, India | demo@careercopilot.ai | +91-9876543210 | github.com/demo-candidate\n\n"
        "PROFESSIONAL SUMMARY\n"
        "Computer Science graduate with hands-on project experience in Python, SQL, Pandas, Scikit-learn, and FastAPI. "
        "Built end-to-end analytics dashboards and NLP classification pipelines.\n\n"
        "EDUCATION\n"
        "B.Tech in Computer Science & Engineering — National Institute of Technology (2022 - 2026), CGPA: 8.6/10\n\n"
        "TECHNICAL SKILLS\n"
        "Languages: Python, SQL | Data & ML: Pandas, NumPy, Scikit-learn, Matplotlib, Excel\n"
        "Backend & Tools: FastAPI, SQLAlchemy, Git, Docker\n\n"
        "PROJECTS\n"
        "Customer Churn Prediction & Dashboard — Built an XGBoost/Scikit-learn churn classifier achieving 0.86 ROC-AUC on 7,000+ records and exposed predictions via FastAPI.\n"
        "E-Commerce Sales SQL Analytics — Designed star-schema SQL queries to analyze cohort retention and top SKU revenue drivers.\n\n"
        "EXPERIENCE\n"
        "Data Analytics Intern, InsightsHub (Sample Experience) — Jan 2026 - May 2026\n"
        "- Automated weekly Python + Excel KPI reporting, reducing manual prep time by 45%.\n"
        "- Cleaned 120k+ transaction rows using Pandas and SQL.\n\n"
        "CERTIFICATIONS\n"
        "Google Data Analytics Professional Certificate (Sample)\n"
    )
    parsed_data = {
        "contact": {
            "name": "Aarav Sharma",
            "email": "demo@careercopilot.ai",
            "phone": "+91-9876543210",
            "location": "Bengaluru, India",
            "links": ["github.com/demo-candidate"],
        },
        "summary": (
            "Computer Science graduate with hands-on project experience in Python, SQL, Pandas, Scikit-learn, and FastAPI."
        ),
        "education": [
            "B.Tech in Computer Science & Engineering — National Institute of Technology (2022 - 2026), CGPA: 8.6/10"
        ],
        "skills": ["Python", "SQL", "Pandas", "NumPy", "Scikit-learn", "Matplotlib", "Excel", "FastAPI", "SQLAlchemy", "Git", "Docker"],
        "experience": [
            "Data Analytics Intern, InsightsHub (Sample Experience) — Jan 2026 - May 2026: Automated weekly Python + Excel KPI reporting, reducing manual prep time by 45%."
        ],
        "projects": [
            "Customer Churn Prediction & Dashboard — Built a Scikit-learn churn classifier (0.86 ROC-AUC) and FastAPI inference service.",
            "E-Commerce Sales SQL Analytics — Cohort retention and SKU revenue analysis in SQL.",
        ],
        "certifications": ["Google Data Analytics Professional Certificate (Sample)"],
    }

    resume = Resume(
        user_id=demo_user.id,
        title="Sample Data & AI Fresher Resume",
        filename="sample_demo_resume.pdf",
        file_type="text",
        raw_text=sample_resume_text,
        parsed_data=parsed_data,
        is_primary=True,
    )
    db.add(resume)
    db.flush()

    db.add(
        ResumeAnalysis(
            resume_id=resume.id,
            user_id=demo_user.id,
            ats_score_estimate=78.0,
            section_scores={
                "structure": 84,
                "summary": 76,
                "skills": 82,
                "projects": 80,
                "experience": 72,
                "clarity": 74,
            },
            strengths=[
                "Quantified impact in internship bullet (45% reduction in manual prep time).",
                "Strong alignment of Python, SQL, Scikit-learn, and FastAPI across projects.",
                "Clear chronological education with CGPA included.",
            ],
            weaknesses=[
                "Missing BI visualization keywords such as Power BI or Tableau for analyst roles.",
                "Project section can include dataset size and business impact metrics for the SQL project.",
            ],
            missing_keywords=["Power BI", "Statistics", "A/B Testing", "PostgreSQL", "Unit Testing"],
            recommendations=[
                "Add Power BI or Tableau dashboarding experience if practiced in coursework.",
                "Include PostgreSQL and Pytest keywords alongside FastAPI and SQLAlchemy.",
                "Tailor the professional summary per target role (Data Analyst vs AI Engineer).",
            ],
            rewritten_summary=(
                "Computer Science graduate specializing in Python, SQL, and machine learning with internship experience "
                "automating KPI pipelines (45% faster reporting) and deploying Scikit-learn + FastAPI services."
            ),
            suggested_bullets=[
                "Analyzed 120,000+ e-commerce transactions in SQL and Pandas, surfacing cohort retention insights for weekly product reviews.",
                "Deployed a Scikit-learn customer churn classifier (0.86 ROC-AUC) behind a validated FastAPI REST endpoint.",
            ],
            grammar_clarity_feedback="Concise active-voice bullets; ensure consistent tense across past internship and project descriptions.",
            provider_used="sample-seed",
            tokens_used=0,
        )
    )

    sample_apps = [
        ("Northstar Analytics (Sample)", "Junior Data Analyst", "Bengaluru, India", "6 - 9 LPA", "Interview", "2026-11-18", "2026-12-05", "Technical SQL + case round scheduled."),
        ("VectorForge Labs (Sample)", "Associate AI / ML Engineer", "Remote", "8 - 12 LPA", "Applied", "2026-11-24", "", "Submitted tailored ML resume."),
        ("CloudScale FinTech (Sample)", "Python Backend Developer", "Pune, India", "6 - 10 LPA", "Assessment", "2026-11-20", "", "Completed FastAPI take-home task."),
        ("QuantLeap Research (Sample)", "Data Science Intern", "Bengaluru, India", "35k / mo", "Wishlist", "", "", "Need to add Power BI project before applying."),
    ]
    for company, title, loc, sal, st, adate, idate, notes in sample_apps:
        db.add(
            JobApplication(
                user_id=demo_user.id,
                company_name=company,
                job_title=title,
                location=loc,
                salary_range=sal,
                status=st,
                applied_date=adate,
                interview_date=idate,
                notes=notes,
            )
        )

    roadmap = LearningRoadmap(
        user_id=demo_user.id,
        target_role="Data Analyst",
        existing_skills=["Python", "SQL", "Pandas", "Excel"],
        missing_skills=["Power BI", "Statistics", "Advanced SQL", "A/B Testing"],
        high_priority_skills=["Power BI", "Advanced SQL", "Statistics"],
        recommended_technical_skills=["Power BI", "DAX", "Window Functions", "Hypothesis Testing"],
        recommended_soft_skills=["Executive Storytelling", "Stakeholder Framing"],
        weekly_goals=[
            "Week 1: Master Advanced SQL (CTEs, Window Functions, Query Optimization)",
            "Week 2: Applied Statistics & Hypothesis Testing for Product Analytics",
            "Week 3: Power BI Data Modeling, DAX Measures, & Interactive Dashboards",
            "Week 4: End-to-End Portfolio Capstone & Mock Case Interviews",
        ],
        project_recommendations=[
            "SaaS Retention & Cohort Dashboard in SQL + Power BI (with DAX churn KPIs)",
            "E-Commerce A/B Test Evaluation Notebook in Python (SciPy + clear business memo)",
        ],
        roadmap_summary="Sample 30-day bridge roadmap closing Power BI, Statistics, and Advanced SQL gaps for Data Analyst roles.",
        progress_percentage=25.0,
        provider_used="sample-seed",
    )
    db.add(roadmap)
    db.flush()

    sample_tasks = [
        (1, 1, "SQL Joins & Aggregations Refresher", "Review multi-table joins, GROUP BY, HAVING, and NULL edge cases.", "learn", "Solve 5 medium SQL queries on aggregation.", True),
        (2, 1, "CTEs & Subqueries Mastery", "Refactor nested subqueries into readable Common Table Expressions.", "practice", "Write a multi-CTE funnel conversion query.", True),
        (3, 1, "Window Functions Deep Dive", "Practice ROW_NUMBER, RANK, DENSE_RANK, LAG, LEAD, and running totals.", "practice", "Compute 7-day rolling revenue and MoM growth.", False),
        (8, 2, "Descriptive Stats & Distributions", "Review mean/median skew, variance, percentiles, and outliers.", "learn", "Profile a sample sales dataset in Pandas.", False),
        (15, 3, "Power BI Star Schema & Relationships", "Learn fact vs dimension tables and cardinality best practices.", "learn", "Model an orders + customers dataset in Power BI.", False),
        (22, 4, "Capstone: End-to-End Analytics Case", "Combine SQL extraction, Python validation, and Power BI storytelling.", "project", "Publish README + dashboard screenshots to GitHub.", False),
    ]
    for day, wk, title, desc, ttype, assign, done in sample_tasks:
        db.add(
            LearningTask(
                roadmap_id=roadmap.id,
                day_number=day,
                week_number=wk,
                title=title,
                description=desc,
                task_type=ttype,
                practice_assignment=assign,
                is_completed=done,
            )
        )

    db.commit()


def _ensure_profile_columns() -> None:
    inspector = inspect(engine)
    if "user_profiles" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("user_profiles")}
        if "apna_url" not in cols:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE user_profiles ADD COLUMN apna_url VARCHAR(500) DEFAULT ''"))


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    _ensure_profile_columns()
    settings = get_settings()
    db = SessionLocal()
    try:
        seed_job_catalog(db)
        if settings.SEED_DEMO_DATA:
            seed_demo_user(db)
    finally:
        db.close()
