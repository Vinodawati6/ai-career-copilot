from typing import List
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.rate_limiter import enforce_ai_rate_limit
from app.core.security import get_current_user, sanitize_text
from app.database.session import get_db
from app.models import Resume, ResumeAnalysis, Skill, User, UserAISettings, UserProfile
from app.schemas.resume import ResumeAnalysisOut, ResumeOut, ResumeTextCreate
from app.services.resume_analyzer import analyze_resume
from app.services.resume_parser import extract_text_from_bytes, parse_resume_text

router = APIRouter(prefix="/resumes", tags=["AI Resume Analyzer"])

ALLOWED_EXTENSIONS = (".pdf", ".docx")


def _serialize_resume(resume: Resume, db: Session) -> ResumeOut:
    latest = (
        db.query(ResumeAnalysis)
        .filter(ResumeAnalysis.resume_id == resume.id)
        .order_by(ResumeAnalysis.created_at.desc())
        .first()
    )
    return ResumeOut(
        id=resume.id,
        title=resume.title,
        filename=resume.filename,
        file_type=resume.file_type,
        raw_text=resume.raw_text,
        parsed_data=resume.parsed_data or {},
        is_primary=resume.is_primary,
        created_at=resume.created_at,
        latest_analysis=ResumeAnalysisOut.model_validate(latest) if latest else None,
    )


def _sync_resume_skills(db: Session, user_id: int, skills: List[str]) -> None:
    existing = {s.name.lower() for s in db.query(Skill).filter(Skill.user_id == user_id).all()}
    for sk in skills[:30]:
        if sk.lower() not in existing:
            db.add(Skill(user_id=user_id, name=sk, category="Technical", proficiency="Intermediate", source="resume"))
            existing.add(sk.lower())


def _resolve_user_target_role(db: Session, user_id: int, explicit_role: str = "") -> str:
    if explicit_role and explicit_role.strip():
        return sanitize_text(explicit_role, 255)
    profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    if profile and profile.target_roles:
        return str(profile.target_roles[0])
    return ""


def _create_and_analyze_resume(
    db: Session,
    user: User,
    title: str,
    filename: str,
    file_type: str,
    raw_text: str,
    target_role: str = "",
) -> ResumeOut:
    parsed = parse_resume_text(raw_text)
    db.query(Resume).filter(Resume.user_id == user.id).update({"is_primary": False})

    resume = Resume(
        user_id=user.id,
        title=sanitize_text(title, 255) or "Uploaded Resume",
        filename=sanitize_text(filename, 255),
        file_type=file_type,
        raw_text=raw_text,
        parsed_data=parsed,
        is_primary=True,
    )
    db.add(resume)
    db.flush()

    _sync_resume_skills(db, user.id, parsed.get("skills", []))

    ai_cfg = db.query(UserAISettings).filter(UserAISettings.user_id == user.id).first()
    resolved_role = _resolve_user_target_role(db, user.id, target_role)
    analysis_dict = analyze_resume(raw_text, parsed, user_settings=ai_cfg, db=db, target_role=resolved_role)

    analysis = ResumeAnalysis(
        resume_id=resume.id,
        user_id=user.id,
        ats_score_estimate=analysis_dict["ats_score_estimate"],
        section_scores=analysis_dict["section_scores"],
        strengths=analysis_dict["strengths"],
        weaknesses=analysis_dict["weaknesses"],
        missing_keywords=analysis_dict["missing_keywords"],
        recommendations=analysis_dict["recommendations"],
        rewritten_summary=analysis_dict["rewritten_summary"],
        suggested_bullets=analysis_dict["suggested_bullets"],
        grammar_clarity_feedback=analysis_dict["grammar_clarity_feedback"],
        provider_used=analysis_dict["provider_used"],
        tokens_used=analysis_dict.get("tokens_used", 0),
    )
    db.add(analysis)
    db.commit()
    db.refresh(resume)
    return _serialize_resume(resume, db)


@router.get("", response_model=List[ResumeOut])
def list_resumes(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
        .all()
    )
    return [_serialize_resume(r, db) for r in rows]


@router.post("/upload", response_model=ResumeOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(enforce_ai_rate_limit)])
async def upload_resume_file(
    file: UploadFile = File(...),
    title: str = Form(default=""),
    target_role: str = Form(default=""),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    filename = file.filename or "resume"
    if not filename.lower().endswith(ALLOWED_EXTENSIONS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Only PDF and DOCX files are allowed.",
        )

    settings = get_settings()
    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    try:
        raw_text, file_type = extract_text_from_bytes(content, filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse resume document: {exc}") from exc

    if len(raw_text.strip()) < 40:
        raise HTTPException(
            status_code=400,
            detail="Could not extract readable text from file. If it is a scanned image PDF, please paste the resume text directly.",
        )

    resolved_title = title.strip() or filename.rsplit(".", 1)[0]
    return _create_and_analyze_resume(db, current_user, resolved_title, filename, file_type, raw_text, target_role=target_role)


@router.post("/text", response_model=ResumeOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(enforce_ai_rate_limit)])
def create_resume_from_text(
    payload: ResumeTextCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw_text = sanitize_text(payload.raw_text, max_length=60000)
    return _create_and_analyze_resume(
        db,
        current_user,
        payload.title,
        f"{payload.title}.txt",
        "text",
        raw_text,
        target_role=payload.target_role,
    )


@router.post("/{resume_id}/analyze", response_model=ResumeAnalysisOut, dependencies=[Depends(enforce_ai_rate_limit)])
def reanalyze_resume(
    resume_id: int,
    target_role: str = Query(default="", max_length=255),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    ai_cfg = db.query(UserAISettings).filter(UserAISettings.user_id == current_user.id).first()
    resolved_role = _resolve_user_target_role(db, current_user.id, target_role)
    analysis_dict = analyze_resume(resume.raw_text, resume.parsed_data or {}, user_settings=ai_cfg, db=db, target_role=resolved_role)

    analysis = ResumeAnalysis(
        resume_id=resume.id,
        user_id=current_user.id,
        ats_score_estimate=analysis_dict["ats_score_estimate"],
        section_scores=analysis_dict["section_scores"],
        strengths=analysis_dict["strengths"],
        weaknesses=analysis_dict["weaknesses"],
        missing_keywords=analysis_dict["missing_keywords"],
        recommendations=analysis_dict["recommendations"],
        rewritten_summary=analysis_dict["rewritten_summary"],
        suggested_bullets=analysis_dict["suggested_bullets"],
        grammar_clarity_feedback=analysis_dict["grammar_clarity_feedback"],
        provider_used=analysis_dict["provider_used"],
        tokens_used=analysis_dict.get("tokens_used", 0),
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return analysis


@router.patch("/{resume_id}/primary", response_model=ResumeOut)
def set_primary_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    db.query(Resume).filter(Resume.user_id == current_user.id).update({"is_primary": False})
    resume.is_primary = True
    db.commit()
    db.refresh(resume)
    return _serialize_resume(resume, db)


@router.delete("/{resume_id}")
def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    db.delete(resume)
    db.commit()
    return {"message": "Resume deleted."}
