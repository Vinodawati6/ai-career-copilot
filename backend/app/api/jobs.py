from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.rate_limiter import enforce_ai_rate_limit
from app.core.security import get_current_user, sanitize_text
from app.database.session import get_db
from app.models import JobDescription, JobMatch, Resume, Skill, User, UserAISettings, UserProfile
from app.schemas.job import JobDiscoveryRequest, JobMatchOut, JobMatchRequest
from app.services.job_matcher import match_resume_to_job
from app.services.job_recommender import recommend_jobs
from app.services.resume_parser import extract_skills_from_text

router = APIRouter(prefix="/jobs", tags=["Job Matching & Discovery"])


@router.post("/match", response_model=JobMatchOut, dependencies=[Depends(enforce_ai_rate_limit)])
def match_job_description(
    payload: JobMatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.resume_id:
        resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id).first()
    else:
        resume = (
            db.query(Resume)
            .filter(Resume.user_id == current_user.id)
            .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
            .first()
        )
    if not resume:
        raise HTTPException(status_code=400, detail="Please upload or save a resume before matching against a job description.")

    jd_text = sanitize_text(payload.job_description, max_length=40000)
    jd_skills = extract_skills_from_text(jd_text)

    jd = JobDescription(
        user_id=current_user.id,
        title=sanitize_text(payload.job_title, 255),
        company=sanitize_text(payload.company, 255),
        raw_text=jd_text,
        parsed_requirements={"skills": jd_skills},
    )
    db.add(jd)
    db.flush()

    ai_cfg = db.query(UserAISettings).filter(UserAISettings.user_id == current_user.id).first()
    res = match_resume_to_job(
        resume_text=resume.raw_text,
        resume_parsed=resume.parsed_data or {},
        job_title=jd.title,
        job_text=jd_text,
        user_settings=ai_cfg,
        db=db,
    )

    match_row = JobMatch(
        user_id=current_user.id,
        resume_id=resume.id,
        job_description_id=jd.id,
        overall_match=res["overall_match"],
        skills_match=res["skills_match"],
        experience_match=res["experience_match"],
        education_match=res["education_match"],
        keyword_match=res["keyword_match"],
        semantic_similarity=res["semantic_similarity"],
        matched_skills=res["matched_skills"],
        missing_skills=res["missing_skills"],
        important_keywords=res["important_keywords"],
        unsatisfied_requirements=res["unsatisfied_requirements"],
        recommendations=res["recommendations"],
        explanation=res["explanation"],
        provider_used=res["provider_used"],
        tokens_used=res.get("tokens_used", 0),
    )
    db.add(match_row)
    db.commit()
    db.refresh(match_row)

    return JobMatchOut(
        id=match_row.id,
        resume_id=match_row.resume_id,
        job_description_id=match_row.job_description_id,
        job_title=jd.title,
        company=jd.company,
        overall_match=match_row.overall_match,
        skills_match=match_row.skills_match,
        experience_match=match_row.experience_match,
        education_match=match_row.education_match,
        keyword_match=match_row.keyword_match,
        semantic_similarity=match_row.semantic_similarity,
        matched_skills=match_row.matched_skills,
        missing_skills=match_row.missing_skills,
        important_keywords=match_row.important_keywords,
        unsatisfied_requirements=match_row.unsatisfied_requirements,
        recommendations=match_row.recommendations,
        explanation=match_row.explanation,
        provider_used=match_row.provider_used,
        created_at=match_row.created_at,
    )


@router.get("/matches", response_model=List[JobMatchOut])
def list_job_matches(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(JobMatch, JobDescription)
        .join(JobDescription, JobMatch.job_description_id == JobDescription.id)
        .filter(JobMatch.user_id == current_user.id)
        .order_by(JobMatch.created_at.desc())
        .limit(20)
        .all()
    )
    return [
        JobMatchOut(
            id=m.id,
            resume_id=m.resume_id,
            job_description_id=m.job_description_id,
            job_title=jd.title,
            company=jd.company,
            overall_match=m.overall_match,
            skills_match=m.skills_match,
            experience_match=m.experience_match,
            education_match=m.education_match,
            keyword_match=m.keyword_match,
            semantic_similarity=m.semantic_similarity,
            matched_skills=m.matched_skills,
            missing_skills=m.missing_skills,
            important_keywords=m.important_keywords,
            unsatisfied_requirements=m.unsatisfied_requirements,
            recommendations=m.recommendations,
            explanation=m.explanation,
            provider_used=m.provider_used,
            created_at=m.created_at,
        )
        for m, jd in rows
    ]


@router.post("/discover")
def discover_jobs(
    payload: JobDiscoveryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    resume = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
        .first()
    )
    user_skills = [s.name for s in db.query(Skill).filter(Skill.user_id == current_user.id).all()]
    resume_skills = (resume.parsed_data or {}).get("skills", []) if resume else []
    combined_skills = list(dict.fromkeys((payload.skills or []) + user_skills + resume_skills))

    target_role = payload.target_role or ((profile.target_roles or [""])[0] if profile else "")
    preferred_location = payload.preferred_location or (profile.location if profile else "")
    experience_level = payload.experience_level or (profile.experience_level if profile else "")
    work_pref = payload.work_preference or (profile.work_preference if profile else "")
    expected_salary = payload.expected_salary or (profile.expected_salary if profile else "")

    return recommend_jobs(
        db=db,
        candidate_skills=combined_skills,
        resume_text=resume.raw_text if resume else "",
        target_role=target_role,
        preferred_location=preferred_location,
        experience_level=experience_level,
        work_preference=work_pref,
        expected_salary=expected_salary,
    )
