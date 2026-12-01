from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, sanitize_text
from app.database.session import get_db
from app.models import JobApplication, User
from app.schemas.application import ApplicationCreate, ApplicationOut, ApplicationUpdate

router = APIRouter(prefix="/applications", tags=["Application Tracker"])


@router.get("", response_model=List[ApplicationOut])
def list_applications(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(JobApplication)
        .filter(JobApplication.user_id == current_user.id)
        .order_by(JobApplication.updated_at.desc())
        .all()
    )


@router.post("", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
def create_application(
    payload: ApplicationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_row = JobApplication(
        user_id=current_user.id,
        company_name=sanitize_text(payload.company_name, 255),
        job_title=sanitize_text(payload.job_title, 255),
        location=sanitize_text(payload.location, 255),
        salary_range=sanitize_text(payload.salary_range, 120),
        job_url=sanitize_text(payload.job_url, 500),
        status=payload.status,
        applied_date=sanitize_text(payload.applied_date, 32),
        interview_date=sanitize_text(payload.interview_date, 32),
        follow_up_date=sanitize_text(payload.follow_up_date, 32),
        notes=sanitize_text(payload.notes, 5000),
    )
    db.add(app_row)
    db.commit()
    db.refresh(app_row)
    return app_row


@router.put("/{app_id}", response_model=ApplicationOut)
def update_application(
    app_id: int,
    payload: ApplicationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_row = (
        db.query(JobApplication)
        .filter(JobApplication.id == app_id, JobApplication.user_id == current_user.id)
        .first()
    )
    if not app_row:
        raise HTTPException(status_code=404, detail="Application not found.")

    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        if isinstance(v, str):
            setattr(app_row, k, sanitize_text(v, 5000))
        else:
            setattr(app_row, k, v)
    db.commit()
    db.refresh(app_row)
    return app_row


@router.delete("/{app_id}")
def delete_application(
    app_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_row = (
        db.query(JobApplication)
        .filter(JobApplication.id == app_id, JobApplication.user_id == current_user.id)
        .first()
    )
    if not app_row:
        raise HTTPException(status_code=404, detail="Application not found.")
    db.delete(app_row)
    db.commit()
    return {"message": "Application deleted."}
