import io
import json
from typing import Any, Dict, Optional

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from fpdf import FPDF
from sqlalchemy.orm import Session

from app.ai.llm_provider import llm_manager
from app.ai.prompt_templates import (
    COVER_LETTER_SYSTEM,
    COVER_LETTER_USER,
    RESUME_TAILOR_SYSTEM,
    RESUME_TAILOR_USER,
)
from app.models.user import UserAISettings


def _pdf_safe(text: str) -> str:
    """Normalizes Unicode punctuation to Latin-1 safe equivalents for standard PDF core fonts."""
    if not text:
        return ""
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2022": "*",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2026": "...",
        "\u00a0": " ",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text.encode("latin-1", errors="replace").decode("latin-1")


def tailor_resume_content(
    content_json: Dict[str, Any],
    target_role: str,
    job_description: str = "",
    user_settings: Optional[UserAISettings] = None,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    prompt = RESUME_TAILOR_USER.format(
        target_role=target_role or "Target Role",
        job_description=job_description[:3000] or "General role alignment",
        resume_json=json.dumps(content_json, indent=2)[:5000],
    )
    llm_res = llm_manager.generate(
        system_prompt=RESUME_TAILOR_SYSTEM,
        user_prompt=prompt,
        user_settings=user_settings,
        db=db,
        expect_json=True,
        temperature=0.25,
    )
    if llm_res and llm_res.parsed_json:
        d = llm_res.parsed_json
        return {
            "professional_summary": str(d.get("professional_summary") or content_json.get("summary", "")),
            "skills_ordered": list(d.get("skills_ordered") or content_json.get("skills", [])),
            "enhanced_experience_bullets": list(d.get("enhanced_experience_bullets") or []),
            "enhanced_project_descriptions": list(d.get("enhanced_project_descriptions") or []),
            "provider_used": f"{llm_res.provider_used}:{llm_res.model_used}",
            "is_demo_mode": False,
        }

    # Fact-preserving deterministic tailoring in Demo Mode
    skills = list(content_json.get("skills", []))
    jd_lower = (job_description + " " + target_role).lower()
    skills_ordered = sorted(skills, key=lambda s: (0 if s.lower() in jd_lower else 1, s.lower()))
    existing_summary = content_json.get("summary", "").strip()
    top_skills = ", ".join(skills_ordered[:5]) if skills_ordered else "relevant technical tools"

    tailored_summary = (
        f"{target_role} candidate with verified hands-on experience in {top_skills}. "
        + (existing_summary if existing_summary else "Focused on building reliable, measurable solutions.")
    ).strip()

    return {
        "professional_summary": tailored_summary,
        "skills_ordered": skills_ordered,
        "enhanced_experience_bullets": list(content_json.get("experience", [])),
        "enhanced_project_descriptions": list(content_json.get("projects", [])),
        "provider_used": "demo-fact-preserving-tailor",
        "is_demo_mode": True,
    }


def generate_cover_letter(
    candidate_facts: Dict[str, Any],
    job_title: str,
    company_name: str,
    job_description: str = "",
    user_settings: Optional[UserAISettings] = None,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    prompt = COVER_LETTER_USER.format(
        job_title=job_title,
        company_name=company_name,
        job_description=job_description[:3000] or f"Standard {job_title} responsibilities",
        candidate_facts=json.dumps(candidate_facts, indent=2)[:4000],
    )
    llm_res = llm_manager.generate(
        system_prompt=COVER_LETTER_SYSTEM,
        user_prompt=prompt,
        user_settings=user_settings,
        db=db,
        expect_json=False,
        temperature=0.35,
    )
    if llm_res and llm_res.content.strip():
        return {
            "content": llm_res.content.strip(),
            "provider_used": f"{llm_res.provider_used}:{llm_res.model_used}",
            "is_demo_mode": False,
        }

    name = candidate_facts.get("full_name") or candidate_facts.get("name") or "Candidate"
    skills = ", ".join(candidate_facts.get("skills", [])[:6]) or "Python, SQL, and analytical problem-solving"
    projects = candidate_facts.get("projects", [])
    project_line = (
        f"In my project work—such as {projects[0]}—I applied these skills to deliver concrete, measurable results."
        if projects
        else "Through my academic and hands-on technical work, I have built a strong foundation in end-to-end execution."
    )

    content = (
        f"Dear Hiring Team at {company_name},\n\n"
        f"I am writing to express my strong interest in the {job_title} position at {company_name}. "
        f"With hands-on experience in {skills}, I am excited about the opportunity to contribute to your team.\n\n"
        f"{project_line} I value clean engineering practices, clear communication, and continuous learning.\n\n"
        f"Thank you for considering my application. I would welcome the chance to discuss how my verified skills and projects align with {company_name}'s goals.\n\n"
        f"Sincerely,\n{name}"
    )
    return {
        "content": content,
        "provider_used": "demo-cover-letter",
        "is_demo_mode": True,
    }


def export_resume_to_pdf(content_json: Dict[str, Any], template_name: str = "modern_ats") -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    accent = (30, 64, 175) if template_name == "modern_ats" else (15, 23, 42) if template_name == "executive_classic" else (67, 56, 202)
    font_family = "Times" if template_name == "executive_classic" else "Helvetica"

    name = _pdf_safe(content_json.get("full_name") or "Candidate Name")
    headline = _pdf_safe(content_json.get("headline") or "")
    contact_parts = [
        content_json.get("email", ""),
        content_json.get("phone", ""),
        content_json.get("location", ""),
        content_json.get("links", ""),
    ]
    contact_line = _pdf_safe(" | ".join([str(p).strip() for p in contact_parts if p and str(p).strip()]))

    pdf.set_font(font_family, "B", 18)
    pdf.set_text_color(*accent)
    pdf.set_x(pdf.l_margin)
    pdf.cell(pdf.epw, 9, name, new_x="LMARGIN", new_y="NEXT")

    if headline:
        pdf.set_font(font_family, "B", 10.5)
        pdf.set_text_color(55, 65, 81)
        pdf.set_x(pdf.l_margin)
        pdf.cell(pdf.epw, 6, headline, new_x="LMARGIN", new_y="NEXT")

    if contact_line:
        pdf.set_font(font_family, "", 9.5)
        pdf.set_text_color(75, 85, 99)
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(pdf.epw, 5, contact_line, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    def add_section(title: str, items: Any, is_paragraph: bool = False) -> None:
        if not items:
            return
        pdf.set_font(font_family, "B", 11.5)
        pdf.set_text_color(*accent)
        pdf.set_x(pdf.l_margin)
        pdf.cell(pdf.epw, 7, _pdf_safe(title.upper()), new_x="LMARGIN", new_y="NEXT")
        y = pdf.get_y()
        pdf.set_draw_color(*accent)
        pdf.line(pdf.l_margin, y, pdf.w - pdf.r_margin, y)
        pdf.ln(2)

        pdf.set_font(font_family, "", 10)
        pdf.set_text_color(17, 24, 39)
        if is_paragraph:
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(pdf.epw, 5.2, _pdf_safe(str(items)), new_x="LMARGIN", new_y="NEXT")
        elif isinstance(items, list):
            if title.lower().endswith("skills"):
                pdf.set_x(pdf.l_margin)
                pdf.multi_cell(pdf.epw, 5.2, _pdf_safe(", ".join(str(x) for x in items)), new_x="LMARGIN", new_y="NEXT")
            else:
                for entry in items:
                    text = _pdf_safe(str(entry).lstrip("-* ").strip())
                    if text:
                        pdf.set_x(pdf.l_margin)
                        pdf.multi_cell(pdf.epw, 5.2, f"- {text}", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

    add_section("Professional Summary", content_json.get("summary", ""), is_paragraph=True)
    add_section("Technical Skills", content_json.get("skills", []))
    add_section("Experience", content_json.get("experience", []))
    add_section("Projects", content_json.get("projects", []))
    add_section("Education", content_json.get("education", []))
    add_section("Certifications", content_json.get("certifications", []))

    return bytes(pdf.output())


def export_resume_to_docx(content_json: Dict[str, Any], template_name: str = "modern_ats") -> bytes:
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.6)
        section.bottom_margin = Inches(0.6)
        section.left_margin = Inches(0.7)
        section.right_margin = Inches(0.7)

    accent = RGBColor(30, 64, 175) if template_name == "modern_ats" else RGBColor(15, 23, 42)

    title_p = doc.add_paragraph()
    title_run = title_p.add_run(str(content_json.get("full_name") or "Candidate Name"))
    title_run.bold = True
    title_run.font.size = Pt(18)
    title_run.font.color.rgb = accent

    if content_json.get("headline"):
        hp = doc.add_paragraph()
        hr = hp.add_run(str(content_json["headline"]))
        hr.bold = True
        hr.font.size = Pt(10.5)

    contact_parts = [
        content_json.get("email", ""),
        content_json.get("phone", ""),
        content_json.get("location", ""),
        content_json.get("links", ""),
    ]
    contact_line = " | ".join([str(p).strip() for p in contact_parts if p and str(p).strip()])
    if contact_line:
        cp = doc.add_paragraph(contact_line)
        cp.runs[0].font.size = Pt(9.5)

    def add_heading_and_body(heading: str, content: Any, paragraph: bool = False) -> None:
        if not content:
            return
        h = doc.add_paragraph()
        h.paragraph_format.space_before = Pt(8)
        h.paragraph_format.space_after = Pt(3)
        r = h.add_run(heading.upper())
        r.bold = True
        r.font.size = Pt(11)
        r.font.color.rgb = accent

        if paragraph:
            p = doc.add_paragraph(str(content))
            p.runs[0].font.size = Pt(10)
        elif isinstance(content, list):
            if heading.lower().endswith("skills"):
                p = doc.add_paragraph(", ".join(str(x) for x in content))
                p.runs[0].font.size = Pt(10)
            else:
                for item in content:
                    p = doc.add_paragraph(style="List Bullet")
                    run = p.add_run(str(item).lstrip("-*• ").strip())
                    run.font.size = Pt(10)

    add_heading_and_body("Professional Summary", content_json.get("summary", ""), paragraph=True)
    add_heading_and_body("Technical Skills", content_json.get("skills", []))
    add_heading_and_body("Experience", content_json.get("experience", []))
    add_heading_and_body("Projects", content_json.get("projects", []))
    add_heading_and_body("Education", content_json.get("education", []))
    add_heading_and_body("Certifications", content_json.get("certifications", []))

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.read()
