from datetime import datetime, timezone
from typing import List
from urllib.parse import quote_plus
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.rate_limiter import enforce_ai_rate_limit
from app.core.security import get_current_user, sanitize_text
from app.database.session import get_db
from app.models import (
    CoverLetter,
    JobApplication,
    JobDescription,
    JobMatch,
    Resume,
    Skill,
    User,
    UserAISettings,
    UserProfile,
)
from app.schemas.application import ApplicationOut
from app.schemas.builder import CoverLetterOut
from app.schemas.job import (
    JobDiscoveryRequest,
    JobMatchOut,
    JobMatchRequest,
    PortalLinksRequest,
    QuickApplyPrepRequest,
)
from app.services.job_matcher import match_resume_to_job
from app.services.job_recommender import recommend_jobs
from app.services.resume_generator import generate_cover_letter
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


@router.post("/portal-links")
def build_portal_search_links(
    payload: PortalLinksRequest,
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

    role = sanitize_text(payload.target_role, 120) or ((profile.target_roles or [""])[0] if profile else "") or "Data Analyst"
    loc = sanitize_text(payload.location, 120) or (profile.location if profile else "") or "India"
    work_pref = (payload.work_preference or (profile.work_preference if profile else "Any")).strip()
    exp_level = (payload.experience_level or (profile.experience_level if profile else "")).strip()

    top_skills = combined_skills[:3]
    keywords_str = " ".join([role] + top_skills).strip()

    linkedin_params = [f"keywords={quote_plus(keywords_str)}", f"location={quote_plus(loc)}"]
    work_mode_map = {"on-site": "1", "remote": "2", "hybrid": "3"}
    if work_pref.lower() in work_mode_map:
        linkedin_params.append(f"f_WT={work_mode_map[work_pref.lower()]}")
    if "fresher" in exp_level.lower() or "entry" in exp_level.lower() or "intern" in exp_level.lower():
        linkedin_params.append("f_E=1%2C2")
    linkedin_search_url = f"https://www.linkedin.com/jobs/search/?{'&'.join(linkedin_params)}"

    apna_query = quote_plus(role)
    apna_loc = quote_plus(loc)
    apna_search_url = f"https://apna.co/jobs?search={apna_query}&location={apna_loc}"

    linkedin_url = (profile.linkedin_url or "") if profile else ""
    apna_url = (profile.apna_url or "") if profile else ""

    return {
        "search_query": keywords_str,
        "target_role": role,
        "location": loc,
        "skills_used": top_skills,
        "linkedin_url": linkedin_url,
        "apna_url": apna_url,
        "linkedin_connected": bool(linkedin_url.strip()),
        "apna_connected": bool(apna_url.strip()),
        "portals": [
            {
                "id": "linkedin",
                "name": "LinkedIn Jobs",
                "search_url": linkedin_search_url,
                "portal_home_url": "https://www.linkedin.com/jobs/",
                "profile_url": linkedin_url,
                "is_connected": bool(linkedin_url.strip()),
                "description": "Opens live LinkedIn Jobs search filtered by your target role, top skills, work mode, and experience level.",
            },
            {
                "id": "apna",
                "name": "Apna Jobs",
                "search_url": apna_search_url,
                "portal_home_url": "https://apna.co/jobs",
                "profile_url": apna_url,
                "is_connected": bool(apna_url.strip()),
                "description": "Opens live Apna Jobs listings tailored to your target role and city for direct fast-apply.",
            },
        ],
    }


@router.post("/quick-apply-prep", dependencies=[Depends(enforce_ai_rate_limit)])
def quick_apply_prep(
    payload: QuickApplyPrepRequest,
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
        raise HTTPException(status_code=400, detail="Please upload or save a resume first before running Quick-Apply Prep.")

    jd_text = sanitize_text(payload.job_description, max_length=40000)
    clean_title = sanitize_text(payload.job_title, 255)
    clean_company = sanitize_text(payload.company, 255) or f"{payload.platform} Employer"
    clean_url = sanitize_text(payload.job_url, 500)
    if clean_url and not clean_url.lower().startswith(("http://", "https://")):
        clean_url = ""
    jd_skills = extract_skills_from_text(jd_text)

    jd = JobDescription(
        user_id=current_user.id,
        title=clean_title,
        company=clean_company,
        raw_text=jd_text,
        parsed_requirements={"skills": jd_skills},
    )
    db.add(jd)
    db.flush()

    ai_cfg = db.query(UserAISettings).filter(UserAISettings.user_id == current_user.id).first()
    res = match_resume_to_job(
        resume_text=resume.raw_text,
        resume_parsed=resume.parsed_data or {},
        job_title=clean_title,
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

    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    skills = [s.name for s in db.query(Skill).filter(Skill.user_id == current_user.id).all()]
    skills = list(dict.fromkeys(skills + (resume.parsed_data or {}).get("skills", [])))
    facts = {
        "full_name": current_user.full_name,
        "headline": profile.headline if profile else "",
        "education": profile.education if profile else "",
        "skills": skills,
        "projects": (resume.parsed_data or {}).get("projects", []),
        "experience": (resume.parsed_data or {}).get("experience", []),
    }
    cl_gen = generate_cover_letter(
        candidate_facts=facts,
        job_title=clean_title,
        company_name=clean_company,
        job_description=jd_text,
        user_settings=ai_cfg,
        db=db,
    )
    cl_row = CoverLetter(
        user_id=current_user.id,
        job_title=clean_title,
        company_name=clean_company,
        content=cl_gen["content"],
        provider_used=cl_gen["provider_used"],
    )
    db.add(cl_row)

    matched_top = ", ".join(res["matched_skills"][:4]) or ", ".join(skills[:3]) or "Python and SQL"
    recruiter_note = (
        f"Hi Hiring Team at {clean_company}, I applied for the {clean_title} role via {payload.platform}. "
        f"My background includes hands-on work in {matched_top}, and I'd love to discuss how my skills align with your team."
    )

    app_out = None
    if payload.log_application:
        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        app_row = JobApplication(
            user_id=current_user.id,
            company_name=clean_company,
            job_title=clean_title,
            location=sanitize_text(payload.location, 255),
            job_url=clean_url,
            status=payload.application_status,
            applied_date=today_str if payload.application_status == "Applied" else "",
            notes=f"Source: {payload.platform} | Match Score: {res['overall_match']}%",
        )
        db.add(app_row)
        db.flush()
        db.refresh(app_row)
        app_out = ApplicationOut.model_validate(app_row)

    db.commit()
    db.refresh(match_row)
    db.refresh(cl_row)

    match_out = JobMatchOut(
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

    return {
        "platform": payload.platform,
        "job_url": clean_url,
        "match": match_out,
        "cover_letter": CoverLetterOut.model_validate(cl_row),
        "recruiter_note": recruiter_note,
        "application": app_out,
    }
