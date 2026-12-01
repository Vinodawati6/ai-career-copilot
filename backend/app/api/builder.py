from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.rate_limiter import enforce_ai_rate_limit
from app.core.security import get_current_user, sanitize_text
from app.database.session import get_db
from app.models import CoverLetter, GeneratedResume, Resume, Skill, User, UserAISettings, UserProfile
from app.schemas.builder import (
    CoverLetterOut,
    CoverLetterRequest,
    GeneratedResumeCreate,
    GeneratedResumeOut,
    TailorRequest,
)
from app.services.resume_generator import (
    export_resume_to_docx,
    export_resume_to_pdf,
    generate_cover_letter,
    tailor_resume_content,
)

router = APIRouter(prefix="/builder", tags=["AI Resume & Cover Letter Builder"])


@router.get("/resumes", response_model=List[GeneratedResumeOut])
def list_generated_resumes(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(GeneratedResume)
        .filter(GeneratedResume.user_id == current_user.id)
        .order_by(GeneratedResume.updated_at.desc())
        .all()
    )


@router.post("/resumes", response_model=GeneratedResumeOut, status_code=status.HTTP_201_CREATED)
def save_generated_resume(
    payload: GeneratedResumeCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = GeneratedResume(
        user_id=current_user.id,
        title=sanitize_text(payload.title, 255),
        target_role=sanitize_text(payload.target_role, 255),
        template_name=payload.template_name,
        content_json=payload.content_json.model_dump(),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/resumes/{resume_id}", response_model=GeneratedResumeOut)
def update_generated_resume(
    resume_id: int,
    payload: GeneratedResumeCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(GeneratedResume)
        .filter(GeneratedResume.id == resume_id, GeneratedResume.user_id == current_user.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Generated resume not found.")
    item.title = sanitize_text(payload.title, 255)
    item.target_role = sanitize_text(payload.target_role, 255)
    item.template_name = payload.template_name
    item.content_json = payload.content_json.model_dump()
    db.commit()
    db.refresh(item)
    return item


@router.delete("/resumes/{resume_id}")
def delete_generated_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(GeneratedResume)
        .filter(GeneratedResume.id == resume_id, GeneratedResume.user_id == current_user.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Generated resume not found.")
    db.delete(item)
    db.commit()
    return {"message": "Generated resume deleted."}


@router.post("/tailor", dependencies=[Depends(enforce_ai_rate_limit)])
def tailor_resume(
    payload: TailorRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ai_cfg = db.query(UserAISettings).filter(UserAISettings.user_id == current_user.id).first()
    return tailor_resume_content(
        content_json=payload.content_json.model_dump(),
        target_role=sanitize_text(payload.target_role, 255),
        job_description=sanitize_text(payload.job_description, 15000),
        user_settings=ai_cfg,
        db=db,
    )


@router.get("/resumes/{resume_id}/export/pdf")
def download_pdf(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(GeneratedResume)
        .filter(GeneratedResume.id == resume_id, GeneratedResume.user_id == current_user.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Generated resume not found.")
    pdf_bytes = export_resume_to_pdf(item.content_json, item.template_name)
    safe_name = (item.title or "resume").replace(" ", "_")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}.pdf"'},
    )


@router.get("/resumes/{resume_id}/export/docx")
def download_docx(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(GeneratedResume)
        .filter(GeneratedResume.id == resume_id, GeneratedResume.user_id == current_user.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Generated resume not found.")
    docx_bytes = export_resume_to_docx(item.content_json, item.template_name)
    safe_name = (item.title or "resume").replace(" ", "_")
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}.docx"'},
    )


@router.get("/cover-letters", response_model=List[CoverLetterOut])
def list_cover_letters(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(CoverLetter)
        .filter(CoverLetter.user_id == current_user.id)
        .order_by(CoverLetter.created_at.desc())
        .all()
    )


@router.post("/cover-letters", response_model=CoverLetterOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(enforce_ai_rate_limit)])
def create_cover_letter(
    payload: CoverLetterRequest,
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
    skills = [s.name for s in db.query(Skill).filter(Skill.user_id == current_user.id).all()]
    if resume and resume.parsed_data:
        skills = list(dict.fromkeys(skills + resume.parsed_data.get("skills", [])))

    facts = {
        "full_name": current_user.full_name,
        "headline": profile.headline if profile else "",
        "education": profile.education if profile else "",
        "skills": skills,
        "projects": (resume.parsed_data or {}).get("projects", []) if resume else [],
        "experience": (resume.parsed_data or {}).get("experience", []) if resume else [],
    }
    ai_cfg = db.query(UserAISettings).filter(UserAISettings.user_id == current_user.id).first()
    gen = generate_cover_letter(
        candidate_facts=facts,
        job_title=sanitize_text(payload.job_title, 255),
        company_name=sanitize_text(payload.company_name, 255),
        job_description=sanitize_text(payload.job_description, 15000),
        user_settings=ai_cfg,
        db=db,
    )

    cl = CoverLetter(
        user_id=current_user.id,
        job_title=sanitize_text(payload.job_title, 255),
        company_name=sanitize_text(payload.company_name, 255),
        content=gen["content"],
        provider_used=gen["provider_used"],
    )
    db.add(cl)
    db.commit()
    db.refresh(cl)
    return cl
