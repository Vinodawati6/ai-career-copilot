import re
from typing import Any, Dict, List, Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sqlalchemy.orm import Session

from app.ai.embeddings import embedding_engine
from app.ai.llm_provider import llm_manager
from app.ai.prompt_templates import JOB_MATCH_SYSTEM, JOB_MATCH_USER
from app.models.user import UserAISettings
from app.services.resume_parser import extract_skills_from_text


def _extract_important_keywords(jd_text: str, top_n: int = 12) -> List[str]:
    skills = extract_skills_from_text(jd_text)
    try:
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=60)
        matrix = vec.fit_transform([jd_text])
        terms = vec.get_feature_names_out()
        scores = matrix.toarray()[0]
        ranked = [terms[i] for i in scores.argsort()[::-1] if len(terms[i]) > 2]
    except ValueError:
        ranked = []

    combined = list(skills)
    seen = {s.lower() for s in combined}
    for term in ranked:
        if term.lower() not in seen and not term.isdigit():
            seen.add(term.lower())
            combined.append(term)
        if len(combined) >= top_n:
            break
    return combined[:top_n]


def _clamp(val: Any, default: float) -> float:
    try:
        return round(max(0.0, min(100.0, float(val))), 1)
    except (TypeError, ValueError):
        return default


def match_resume_to_job(
    resume_text: str,
    resume_parsed: Dict[str, Any],
    job_title: str,
    job_text: str,
    user_settings: Optional[UserAISettings] = None,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    resume_skills = resume_parsed.get("skills") or extract_skills_from_text(resume_text)
    jd_skills = extract_skills_from_text(job_text)
    important_keywords = _extract_important_keywords(job_text, top_n=12)

    resume_skill_map = {s.lower(): s for s in resume_skills}
    jd_skill_map = {s.lower(): s for s in jd_skills}

    matched_skills = [jd_skill_map[k] for k in jd_skill_map if k in resume_skill_map]
    missing_skills = [jd_skill_map[k] for k in jd_skill_map if k not in resume_skill_map]

    # Skills match
    if jd_skill_map:
        skills_match = round((len(matched_skills) / len(jd_skill_map)) * 100.0, 1)
    else:
        skills_match = 65.0

    # Semantic similarity (SentenceTransformer or TF-IDF cosine)
    sem_sim = embedding_engine.similarity(resume_text, job_text)
    semantic_pct = round(sem_sim * 100.0, 1)

    # Keyword match
    resume_lower = resume_text.lower()
    kw_hits = sum(1 for kw in important_keywords if kw.lower() in resume_lower)
    keyword_match = round((kw_hits / max(1, len(important_keywords))) * 100.0, 1)

    # Education match heuristic
    edu_required = re.search(r"\b(b\.?tech|b\.?e\.?|bachelor|master|m\.?tech|computer science|degree|graduate)\b", job_text, re.IGNORECASE)
    has_edu = bool(resume_parsed.get("education")) or bool(
        re.search(r"\b(b\.?tech|b\.?e\.?|bachelor|master|m\.?tech|b\.?sc|university|college|cgpa)\b", resume_text, re.IGNORECASE)
    )
    education_match = 90.0 if (has_edu and edu_required) else (80.0 if has_edu else 50.0)

    # Experience match heuristic
    exp_years_req = re.search(r"(\d+)\+?\s*(?:years|yrs)", job_text, re.IGNORECASE)
    has_exp = bool(resume_parsed.get("experience")) or bool(resume_parsed.get("projects"))
    if exp_years_req:
        yrs_req = int(exp_years_req.group(1))
        if yrs_req <= 1 and has_exp:
            experience_match = 82.0
        elif yrs_req >= 3 and len(resume_parsed.get("experience", [])) < 2:
            experience_match = 52.0
        else:
            experience_match = 72.0 if has_exp else 45.0
    else:
        experience_match = 80.0 if has_exp else 55.0

    overall_baseline = round(
        0.38 * skills_match
        + 0.24 * keyword_match
        + 0.16 * semantic_pct
        + 0.12 * experience_match
        + 0.10 * education_match,
        1,
    )

    unsatisfied = []
    if missing_skills:
        unsatisfied.append(f"Missing technical/domain skills mentioned in JD: {', '.join(missing_skills[:6])}.")
    if exp_years_req and int(exp_years_req.group(1)) >= 2 and len(resume_parsed.get("experience", [])) < 2:
        unsatisfied.append(f"Job asks for {exp_years_req.group(1)}+ years of experience; highlight internships and production-grade projects.")

    recommendations = []
    if missing_skills:
        recommendations.append(f"Prioritize learning or showcasing projects with: {', '.join(missing_skills[:4])}.")
    recommendations.append("Mirror exact phrasing from the job description in your Skills and Project sections where truthful.")
    recommendations.append("Quantify outcomes in your top 3 bullets so recruiters immediately see relevant impact.")

    explanation = (
        f"Your resume achieves an estimated {overall_baseline}% match for {job_title or 'this role'}, "
        f"matching {len(matched_skills)} of {max(1, len(jd_skills))} identified JD skills ({skills_match}% skills match) "
        f"and scoring {semantic_pct}% on semantic content similarity ({embedding_engine.engine_name}). "
        + (
            f"Key gaps to address are {', '.join(missing_skills[:4])}."
            if missing_skills
            else "Your listed skillset aligns strongly with the core keywords in the job description."
        )
    )

    prompt = JOB_MATCH_USER.format(
        resume_skills=", ".join(resume_skills),
        resume_text=resume_text[:5500],
        job_title=job_title or "Target Role",
        job_text=job_text[:5500],
        baseline_overall=overall_baseline,
        baseline_skills=skills_match,
        baseline_semantic=semantic_pct,
        matched_skills=", ".join(matched_skills) or "None",
        missing_skills=", ".join(missing_skills) or "None",
    )

    llm_res = llm_manager.generate(
        system_prompt=JOB_MATCH_SYSTEM,
        user_prompt=prompt,
        user_settings=user_settings,
        db=db,
        expect_json=True,
        temperature=0.2,
    )

    if llm_res and llm_res.parsed_json:
        d = llm_res.parsed_json
        return {
            "overall_match": _clamp(d.get("overall_match"), overall_baseline),
            "skills_match": _clamp(d.get("skills_match"), skills_match),
            "experience_match": _clamp(d.get("experience_match"), experience_match),
            "education_match": _clamp(d.get("education_match"), education_match),
            "keyword_match": _clamp(d.get("keyword_match"), keyword_match),
            "semantic_similarity": semantic_pct,
            "matched_skills": list(d.get("matched_skills") or matched_skills),
            "missing_skills": list(d.get("missing_skills") or missing_skills),
            "important_keywords": list(d.get("important_keywords") or important_keywords),
            "unsatisfied_requirements": list(d.get("unsatisfied_requirements") or unsatisfied),
            "recommendations": list(d.get("recommendations") or recommendations),
            "explanation": str(d.get("explanation") or explanation),
            "provider_used": f"{llm_res.provider_used}:{llm_res.model_used}",
            "tokens_used": llm_res.tokens_used,
            "is_demo_mode": False,
        }

    return {
        "overall_match": overall_baseline,
        "skills_match": skills_match,
        "experience_match": experience_match,
        "education_match": education_match,
        "keyword_match": keyword_match,
        "semantic_similarity": semantic_pct,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "important_keywords": important_keywords,
        "unsatisfied_requirements": unsatisfied,
        "recommendations": recommendations,
        "explanation": explanation,
        "provider_used": f"demo-{embedding_engine.engine_name}",
        "tokens_used": 0,
        "is_demo_mode": True,
    }
