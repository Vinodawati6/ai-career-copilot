import io
import re
from typing import Dict, List, Tuple

from docx import Document
from pypdf import PdfReader

from app.core.security import sanitize_text

KNOWN_SKILLS: List[str] = [
    "Python", "SQL", "R", "Java", "JavaScript", "TypeScript", "C++", "Scala", "Go",
    "Pandas", "NumPy", "Scikit-learn", "SciPy", "Statsmodels", "XGBoost", "LightGBM",
    "PyTorch", "TensorFlow", "Keras", "Hugging Face", "Transformers", "LangChain", "LlamaIndex",
    "NLP", "Computer Vision", "Deep Learning", "Machine Learning", "LLMs", "RAG",
    "Prompt Engineering", "Generative AI", "Fine-tuning", "Vector Databases", "FAISS", "Pinecone", "ChromaDB",
    "FastAPI", "Django", "Flask", "REST APIs", "GraphQL", "Pydantic", "SQLAlchemy", "Alembic",
    "React", "Next.js", "Vite", "Tailwind CSS", "HTML", "CSS", "Node.js",
    "PostgreSQL", "MySQL", "SQLite", "MongoDB", "Redis", "Snowflake", "BigQuery", "Redshift",
    "Power BI", "Tableau", "Excel", "DAX", "Looker", "Matplotlib", "Seaborn", "Plotly",
    "Statistics", "A/B Testing", "Hypothesis Testing", "Probability", "Linear Algebra",
    "ETL", "ELT", "dbt", "Apache Spark", "Airflow", "Kafka", "Data Warehousing", "Data Modeling",
    "Data Cleaning", "EDA", "Feature Engineering", "Time Series",
    "Docker", "Kubernetes", "Git", "GitHub", "CI/CD", "AWS", "GCP", "Azure", "Linux",
    "Pytest", "Unit Testing", "JWT", "OAuth2",
    "Communication", "Problem Solving", "Stakeholder Management", "Leadership", "Agile", "Scrum",
]

SECTION_HEADERS = {
    "summary": ["summary", "professional summary", "profile", "objective", "about me"],
    "education": ["education", "academic background", "qualifications", "academics"],
    "skills": ["skills", "technical skills", "core competencies", "technologies", "tech stack"],
    "experience": ["experience", "work experience", "employment", "internships", "internship", "professional experience"],
    "projects": ["projects", "academic projects", "personal projects", "key projects"],
    "certifications": ["certifications", "certificates", "licenses", "achievements", "awards"],
}


def extract_text_from_bytes(file_bytes: bytes, filename: str) -> Tuple[str, str]:
    """Extracts clean text from PDF or DOCX bytes. Returns (text, file_type)."""
    lower = filename.lower()
    if lower.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(file_bytes))
        pages = []
        for page in reader.pages:
            page_text = page.extract_text() or ""
            if page_text.strip():
                pages.append(page_text)
        raw = "\n".join(pages)
        return sanitize_text(raw, max_length=60000), "pdf"

    if lower.endswith(".docx"):
        doc = Document(io.BytesIO(file_bytes))
        parts: List[str] = []
        for para in doc.paragraphs:
            if para.text.strip():
                parts.append(para.text.strip())
        for table in doc.tables:
            for row in table.rows:
                row_txt = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_txt:
                    parts.append(row_txt)
        raw = "\n".join(parts)
        return sanitize_text(raw, max_length=60000), "docx"

    raise ValueError("Unsupported file format. Please upload a PDF or DOCX resume.")


def extract_skills_from_text(text: str) -> List[str]:
    """Matches known technical and soft skills using boundary-safe regex."""
    found: List[str] = []
    seen = set()
    for skill in KNOWN_SKILLS:
        escaped = re.escape(skill)
        # Allow punctuation boundaries like C++, Next.js, Scikit-learn
        pattern = rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])"
        if re.search(pattern, text, re.IGNORECASE):
            key = skill.lower()
            if key not in seen:
                seen.add(key)
                found.append(skill)
    return found


def _segment_sections(text: str) -> Dict[str, List[str]]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    buckets: Dict[str, List[str]] = {
        "header": [],
        "summary": [],
        "education": [],
        "skills": [],
        "experience": [],
        "projects": [],
        "certifications": [],
    }
    current = "header"

    for line in lines:
        normalized = re.sub(r"[:\-_|]+$", "", line.strip()).strip().lower()
        matched_section = None
        if len(normalized) <= 40:
            for sec_name, aliases in SECTION_HEADERS.items():
                if normalized in aliases:
                    matched_section = sec_name
                    break
        if matched_section:
            current = matched_section
            continue
        buckets[current].append(line)

    return buckets


def parse_resume_text(raw_text: str) -> Dict[str, object]:
    """Parses raw resume text into structured sections using NLP/regex heuristics."""
    cleaned = sanitize_text(raw_text, max_length=60000)
    buckets = _segment_sections(cleaned)

    # Contact extraction
    email_match = re.search(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", cleaned)
    phone_match = re.search(r"(?:\+?\d{1,3}[\s\-]?)?(?:\(?\d{3,5}\)?[\s\-]?)?\d{3,5}[\s\-]?\d{4}", cleaned)
    links = re.findall(r"(?:https?://)?(?:www\.)?(?:github\.com|linkedin\.com|kaggle\.com|portfolio)[^\s,|;]*", cleaned, re.IGNORECASE)

    header_lines = buckets["header"]
    candidate_name = ""
    location = ""
    for line in header_lines[:4]:
        if "@" not in line and not re.search(r"\d{5,}", line) and len(line.split()) <= 5:
            if not candidate_name:
                candidate_name = line
        if re.search(r"\b(India|USA|UK|Remote|Bengaluru|Bangalore|Hyderabad|Pune|Mumbai|Delhi|Chennai|New York|San Francisco|London)\b", line, re.IGNORECASE):
            location = line

    skills = extract_skills_from_text(cleaned)
    # Also parse comma/pipe separated tokens in explicit Skills section
    for line in buckets["skills"]:
        cleaned_line = re.sub(r"^[A-Za-z\s&]+:\s*", "", line)
        for token in re.split(r"[,|•;/]", cleaned_line):
            tok = token.strip()
            if 2 <= len(tok) <= 32 and tok.lower() not in {s.lower() for s in skills}:
                if len(tok.split()) <= 3:
                    skills.append(tok)

    summary_text = " ".join(buckets["summary"])[:1200]
    if not summary_text and len(header_lines) > 2:
        # Fallback if summary wasn't explicitly titled
        long_lines = [l for l in header_lines if len(l.split()) > 12]
        summary_text = " ".join(long_lines)[:600]

    return {
        "contact": {
            "name": candidate_name,
            "email": email_match.group(0) if email_match else "",
            "phone": phone_match.group(0).strip() if phone_match else "",
            "location": location[:120],
            "links": list(dict.fromkeys(links))[:6],
        },
        "summary": summary_text,
        "education": buckets["education"][:12],
        "skills": skills[:50],
        "experience": buckets["experience"][:30],
        "projects": buckets["projects"][:25],
        "certifications": buckets["certifications"][:15],
    }
