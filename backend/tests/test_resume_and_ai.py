import io
from docx import Document
from fpdf import FPDF

from app.ai.llm_provider import extract_json_from_text
from app.services.resume_analyzer import analyze_resume
from app.services.resume_parser import parse_resume_text
from tests.test_auth_and_isolation import register_and_headers


def _make_sample_docx_bytes(text: str) -> bytes:
    doc = Document()
    for line in text.splitlines():
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _make_sample_pdf_bytes(text: str) -> bytes:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    for line in text.splitlines():
        pdf.cell(0, 6, line, new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


SAMPLE_RESUME = """Priya Nair
priya.nair@example.com | +91-9123456789 | Bengaluru, India | github.com/priyanair

SUMMARY
Aspiring Data Analyst with projects in Python, SQL, Pandas, and Excel.

EDUCATION
B.Tech in Information Technology - 2026

SKILLS
Python, SQL, Pandas, NumPy, Excel, Git, FastAPI

PROJECTS
Retail Demand Forecasting - Built a regression model in Scikit-learn improving forecast accuracy by 18%.

EXPERIENCE
Analytics Intern, RetailPulse - Automated weekly SQL KPI reports reducing prep time by 35%.
"""


def test_docx_and_pdf_upload_and_analysis(client):
    headers = register_and_headers(client, "resumeuser@example.com", "Priya Nair")

    docx_bytes = _make_sample_docx_bytes(SAMPLE_RESUME)
    resp = client.post(
        "/api/v1/resumes/upload",
        files={"file": ("priya_resume.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["file_type"] == "docx"
    assert "Python" in data["parsed_data"]["skills"]
    assert data["latest_analysis"]["ats_score_estimate"] > 0
    assert "estimate" in data["latest_analysis"]["is_estimate_disclaimer"].lower()

    pdf_bytes = _make_sample_pdf_bytes(SAMPLE_RESUME)
    pdf_resp = client.post(
        "/api/v1/resumes/upload",
        files={"file": ("priya_resume.pdf", pdf_bytes, "application/pdf")},
        headers=headers,
    )
    assert pdf_resp.status_code == 201, pdf_resp.text
    assert pdf_resp.json()["file_type"] == "pdf"


def test_invalid_file_type_rejected(client):
    headers = register_and_headers(client, "badfile@example.com", "Bad File")
    resp = client.post(
        "/api/v1/resumes/upload",
        files={"file": ("malware.exe", b"MZ12345", "application/octet-stream")},
        headers=headers,
    )
    assert resp.status_code == 400


def test_ai_json_extraction_and_validation():
    raw = '```json\n{"ats_score_estimate": 84.5, "strengths": ["Strong Python"]}\n```'
    parsed = extract_json_from_text(raw)
    assert parsed is not None
    assert parsed["ats_score_estimate"] == 84.5

    parsed_resume = parse_resume_text(SAMPLE_RESUME)
    analysis = analyze_resume(SAMPLE_RESUME, parsed_resume)
    assert 0 <= analysis["ats_score_estimate"] <= 100
    assert len(analysis["strengths"]) >= 1
    assert isinstance(analysis["section_scores"], dict)

    fs_analysis = analyze_resume(SAMPLE_RESUME, parsed_resume, target_role="Full Stack Developer")
    assert "React" in fs_analysis["missing_keywords"]
    assert "TypeScript" in fs_analysis["missing_keywords"]
