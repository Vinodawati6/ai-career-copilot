import logging
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy.orm import Session

from app.ai.embeddings import embedding_engine
from app.core.config import get_settings
from app.models.job import JobCatalogItem

logger = logging.getLogger(__name__)


def _fetch_remotive_jobs(target_role: str, limit: int = 8) -> List[Dict[str, Any]]:
    """Optional verified public Remotive remote jobs feed when ENABLE_EXTERNAL_JOB_FEED=true."""
    try:
        with httpx.Client(timeout=8.0) as client:
            resp = client.get("https://remotive.com/api/remote-jobs", params={"search": target_role, "limit": limit})
            resp.raise_for_status()
            jobs = resp.json().get("jobs", [])
        results = []
        for j in jobs[:limit]:
            results.append(
                {
                    "id": f"remotive-{j.get('id')}",
                    "title": j.get("title", ""),
                    "company": j.get("company_name", ""),
                    "location": j.get("candidate_required_location", "Remote"),
                    "work_mode": "Remote",
                    "experience_level": "Varies",
                    "salary_range": j.get("salary") or "Not specified",
                    "required_skills": j.get("tags", [])[:8],
                    "description": (j.get("description") or "")[:600],
                    "apply_url": j.get("url", ""),
                    "source": "Remotive Public API",
                    "is_sample_data": False,
                }
            )
        return results
    except Exception as exc:
        logger.warning("External job feed unavailable: %s", exc)
        return []


def recommend_jobs(
    db: Session,
    candidate_skills: List[str],
    resume_text: str = "",
    target_role: str = "",
    preferred_location: str = "",
    experience_level: str = "",
    work_preference: str = "",
    expected_salary: str = "",
) -> Dict[str, Any]:
    catalog_rows = db.query(JobCatalogItem).all()
    candidates: List[Dict[str, Any]] = [
        {
            "id": row.id,
            "title": row.title,
            "company": row.company,
            "location": row.location,
            "work_mode": row.work_mode,
            "experience_level": row.experience_level,
            "salary_range": row.salary_range,
            "required_skills": row.required_skills or [],
            "description": row.description,
            "apply_url": row.apply_url or "",
            "source": row.source,
            "is_sample_data": row.is_sample_data,
        }
        for row in catalog_rows
    ]

    settings = get_settings()
    if settings.ENABLE_EXTERNAL_JOB_FEED and target_role:
        candidates.extend(_fetch_remotive_jobs(target_role, limit=6))

    if not candidates:
        return {"jobs": [], "engine": embedding_engine.engine_name}

    query_text = " ".join(
        part
        for part in [
            target_role,
            " ".join(candidate_skills),
            resume_text[:1500],
            preferred_location,
            experience_level,
        ]
        if part
    )
    docs = [
        f"{c['title']} {c['company']} {' '.join(c['required_skills'])} {c['description']} {c['location']} {c['work_mode']}"
        for c in candidates
    ]
    semantic_scores = embedding_engine.rank_documents(query_text, docs)

    cand_skill_set = {s.lower() for s in candidate_skills}
    ranked_jobs = []

    for idx, job in enumerate(candidates):
        req_skills = job["required_skills"]
        matched = [s for s in req_skills if s.lower() in cand_skill_set]
        missing = [s for s in req_skills if s.lower() not in cand_skill_set]
        skill_overlap = (len(matched) / max(1, len(req_skills))) * 100.0 if req_skills else 50.0
        sem_score = semantic_scores[idx] * 100.0

        pref_bonus = 0.0
        reasons = []
        if matched:
            reasons.append(f"Matches {len(matched)}/{len(req_skills)} required skills ({', '.join(matched[:4])})")
        if target_role and target_role.lower() in job["title"].lower():
            pref_bonus += 10.0
            reasons.append(f"Title aligns directly with target role '{target_role}'")
        if preferred_location and preferred_location.lower() in job["location"].lower():
            pref_bonus += 6.0
            reasons.append(f"Matches preferred location ({job['location']})")
        if work_preference and work_preference.lower() not in {"any", ""} and work_preference.lower() == job["work_mode"].lower():
            pref_bonus += 5.0
            reasons.append(f"Matches {job['work_mode']} preference")
        if experience_level and experience_level.lower() in job["experience_level"].lower():
            pref_bonus += 4.0

        match_score = round(min(98.0, 0.50 * skill_overlap + 0.35 * sem_score + pref_bonus + 10.0), 1)
        if not reasons:
            reasons.append(f"Semantic similarity score of {round(sem_score, 1)}% against your skills and profile.")

        ranked_jobs.append(
            {
                **job,
                "match_score": match_score,
                "matched_skills": matched,
                "missing_skills": missing,
                "why_matches": "; ".join(reasons),
            }
        )

    ranked_jobs.sort(key=lambda x: x["match_score"], reverse=True)
    return {
        "jobs": ranked_jobs,
        "engine": embedding_engine.engine_name,
        "expected_salary_note": expected_salary,
    }
