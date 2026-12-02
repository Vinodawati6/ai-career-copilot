import json
import re
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.ai.llm_provider import llm_manager
from app.ai.prompt_templates import RESUME_ANALYSIS_SYSTEM, RESUME_ANALYSIS_USER
from app.models.user import UserAISettings
from app.services.skill_gap_analyzer import ROLE_BENCHMARKS

ACTION_VERBS = {
    "built", "designed", "developed", "implemented", "analyzed", "automated", "deployed",
    "created", "optimized", "improved", "reduced", "increased", "led", "engineered",
    "trained", "evaluated", "architected", "integrated", "delivered", "researched",
}

ROLE_CORE_KEYWORDS = [
    "Python", "SQL", "FastAPI", "Machine Learning", "Scikit-learn", "Pandas", "Docker",
    "Git", "Power BI", "Statistics", "PostgreSQL", "Pytest", "REST APIs", "NLP", "LLMs",
]


def _resolve_target_keywords(target_role: str) -> List[str]:
    if not target_role or not target_role.strip():
        return ROLE_CORE_KEYWORDS
    lower = target_role.lower()
    for key, bench in ROLE_BENCHMARKS.items():
        if key in lower or all(w in lower for w in key.split()):
            return bench["technical"]
    for key, bench in ROLE_BENCHMARKS.items():
        if any(w in lower for w in key.split() if len(w) > 2):
            return bench["technical"]
    return ROLE_CORE_KEYWORDS


def _clamp_score(val: Any, default: float = 65.0) -> float:
    try:
        num = float(val)
        return round(max(0.0, min(100.0, num)), 1)
    except (TypeError, ValueError):
        return default


def _compute_heuristic_baseline(
    raw_text: str,
    parsed: Dict[str, Any],
    target_role: str = "",
) -> Dict[str, Any]:
    words = raw_text.split()
    word_count = len(words)
    contact = parsed.get("contact", {})
    skills = parsed.get("skills", [])
    education = parsed.get("education", [])
    experience = parsed.get("experience", [])
    projects = parsed.get("projects", [])
    certifications = parsed.get("certifications", [])
    summary = parsed.get("summary", "")

    # Structure score
    structure = 40.0
    if contact.get("email"):
        structure += 12
    if contact.get("phone"):
        structure += 8
    if education:
        structure += 12
    if skills:
        structure += 12
    if projects or experience:
        structure += 10
    if 250 <= word_count <= 900:
        structure += 6

    summary_score = 45.0 + (35.0 if len(summary.split()) >= 15 else 15.0 if summary else 0.0)
    skills_score = min(96.0, 35.0 + len(skills) * 4.5)
    projects_score = min(94.0, 30.0 + len(projects) * 14.0) if projects else 42.0
    experience_score = min(94.0, 35.0 + len(experience) * 10.0) if experience else 48.0

    # Clarity & impact metrics
    quantified_hits = len(re.findall(r"\b\d+(?:\.\d+)?%|\b\d+\+|\$\d+|\b\d+k\b", raw_text, re.IGNORECASE))
    verb_hits = sum(1 for w in words if w.lower().strip(",.;:") in ACTION_VERBS)
    clarity_score = min(95.0, 48.0 + quantified_hits * 7.0 + min(20.0, verb_hits * 2.5))

    overall = round(
        0.18 * structure
        + 0.12 * summary_score
        + 0.24 * skills_score
        + 0.18 * projects_score
        + 0.14 * experience_score
        + 0.14 * clarity_score,
        1,
    )

    present_lower = {s.lower() for s in skills}
    role_keywords = _resolve_target_keywords(target_role)
    missing_kw = [kw for kw in role_keywords if kw.lower() not in present_lower][:8]

    strengths: List[str] = []
    if len(skills) >= 6:
        strengths.append(f"Demonstrates a solid technical toolkit ({len(skills)} recognized skills including {', '.join(skills[:5])}).")
    if quantified_hits > 0:
        strengths.append(f"Includes {quantified_hits} quantified metric(s), improving ATS & recruiter scannability.")
    if projects:
        strengths.append(f"Features {len(projects)} project line(s) showing practical hands-on application.")
    if contact.get("links"):
        strengths.append("Includes verifiable portfolio/profile links (GitHub/LinkedIn).")
    if not strengths:
        strengths.append("Resume text was successfully extracted and parsed into structured sections.")

    weaknesses: List[str] = []
    if not summary:
        weaknesses.append("No dedicated Professional Summary section detected at the top of the resume.")
    if quantified_hits < 2:
        weaknesses.append("Few quantified outcomes (%, latency, dataset scale, or business KPIs) in bullets.")
    if len(skills) < 6:
        weaknesses.append("Technical skills section is sparse; add specific tools, frameworks, and databases you know.")
    if not experience and not projects:
        weaknesses.append("Experience and Projects sections were not clearly segmented with standard ATS headings.")
    if not certifications:
        weaknesses.append("No certifications or relevant coursework highlights detected (optional but helpful for freshers).")

    recommendations = [
        "Use standard ATS section headings: Summary, Technical Skills, Experience, Projects, Education.",
        "Start every experience and project bullet with a strong action verb and include measurable impact where true.",
    ]
    if missing_kw:
        recommendations.append(f"Consider adding relevant verified skills/keywords if applicable to your background: {', '.join(missing_kw[:5])}.")
    if word_count < 220:
        recommendations.append("Expand project descriptions with architecture, tools used, and concrete outcomes (aim for 350-650 words).")

    top_skills = ", ".join(skills[:5]) if skills else "Python, SQL, and analytical problem-solving"
    role_hint = target_role.strip() if target_role and target_role.strip() else "Aspiring AI / Data Professional"
    if role_hint == "Aspiring AI / Data Professional":
        if any(s.lower() in {"react", "typescript", "javascript"} for s in skills):
            role_hint = "Full-Stack / Software Engineer"
        elif any(s.lower() in {"power bi", "tableau", "excel"} for s in skills):
            role_hint = "Data & Business Intelligence Analyst"

    rewritten_summary = (
        f"{role_hint} with hands-on experience in {top_skills}. "
        f"{'Proven track record across ' + str(len(projects)) + ' technical project entries ' if projects else ''}"
        f"focused on building clean, measurable, production-minded solutions."
    ).strip()

    suggested_bullets = []
    for item in (experience[:2] + projects[:2]):
        clean_item = item.lstrip("-•* ").strip()
        if len(clean_item) > 15:
            suggested_bullets.append(
                f"Engineered and delivered {clean_item[:140]}{'...' if len(clean_item) > 140 else ''} using {top_skills}."
            )
    if not suggested_bullets:
        suggested_bullets.append(
            f"Built an end-to-end portfolio project utilizing {top_skills}, documenting methodology, validation metrics, and reproducible code on GitHub."
        )

    return {
        "ats_score_estimate": _clamp_score(overall),
        "section_scores": {
            "structure": _clamp_score(structure),
            "summary": _clamp_score(summary_score),
            "skills": _clamp_score(skills_score),
            "projects": _clamp_score(projects_score),
            "experience": _clamp_score(experience_score),
            "clarity": _clamp_score(clarity_score),
        },
        "strengths": strengths,
        "weaknesses": weaknesses,
        "missing_keywords": missing_kw,
        "recommendations": recommendations,
        "rewritten_summary": rewritten_summary,
        "suggested_bullets": suggested_bullets,
        "grammar_clarity_feedback": (
            f"Detected {word_count} words, {verb_hits} action-verb occurrences, and {quantified_hits} quantified metric(s). "
            "Keep bullet points concise (1-2 lines each) and maintain consistent past tense for completed work."
        ),
    }


def analyze_resume(
    raw_text: str,
    parsed_data: Dict[str, Any],
    user_settings: Optional[UserAISettings] = None,
    db: Optional[Session] = None,
    target_role: str = "",
) -> Dict[str, Any]:
    baseline = _compute_heuristic_baseline(raw_text, parsed_data, target_role=target_role)

    prompt = RESUME_ANALYSIS_USER.format(
        target_role=target_role or "General Technical / Data / AI Role",
        parsed_summary=json.dumps(parsed_data, indent=2)[:4000],
        resume_text=raw_text[:8000],
        baseline_score=baseline["ats_score_estimate"],
    )
    llm_res = llm_manager.generate(
        system_prompt=RESUME_ANALYSIS_SYSTEM,
        user_prompt=prompt,
        user_settings=user_settings,
        db=db,
        expect_json=True,
        temperature=0.25,
    )

    if llm_res and llm_res.parsed_json:
        data = llm_res.parsed_json
        sec = data.get("section_scores", {})
        return {
            "ats_score_estimate": _clamp_score(data.get("ats_score_estimate"), baseline["ats_score_estimate"]),
            "section_scores": {
                "structure": _clamp_score(sec.get("structure"), baseline["section_scores"]["structure"]),
                "summary": _clamp_score(sec.get("summary"), baseline["section_scores"]["summary"]),
                "skills": _clamp_score(sec.get("skills"), baseline["section_scores"]["skills"]),
                "projects": _clamp_score(sec.get("projects"), baseline["section_scores"]["projects"]),
                "experience": _clamp_score(sec.get("experience"), baseline["section_scores"]["experience"]),
                "clarity": _clamp_score(sec.get("clarity"), baseline["section_scores"]["clarity"]),
            },
            "strengths": list(data.get("strengths") or baseline["strengths"])[:8],
            "weaknesses": list(data.get("weaknesses") or baseline["weaknesses"])[:8],
            "missing_keywords": list(data.get("missing_keywords") or baseline["missing_keywords"])[:12],
            "recommendations": list(data.get("recommendations") or baseline["recommendations"])[:8],
            "rewritten_summary": str(data.get("rewritten_summary") or baseline["rewritten_summary"]),
            "suggested_bullets": list(data.get("suggested_bullets") or baseline["suggested_bullets"])[:6],
            "grammar_clarity_feedback": str(data.get("grammar_clarity_feedback") or baseline["grammar_clarity_feedback"]),
            "provider_used": f"{llm_res.provider_used}:{llm_res.model_used}",
            "tokens_used": llm_res.tokens_used,
            "is_demo_mode": False,
        }

    baseline["provider_used"] = "demo-nlp-heuristic"
    baseline["tokens_used"] = 0
    baseline["is_demo_mode"] = True
    return baseline
