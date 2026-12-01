from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.rate_limiter import enforce_ai_rate_limit
from app.core.security import get_current_user, sanitize_text
from app.database.session import get_db
from app.models import LearningRoadmap, LearningTask, Resume, Skill, User, UserAISettings
from app.schemas.skill import LearningRoadmapOut, SkillCreate, SkillGapRequest, SkillOut
from app.services.skill_gap_analyzer import analyze_skill_gap_and_roadmap

router = APIRouter(prefix="/skills", tags=["Skill Gap & Learning Roadmaps"])


@router.get("", response_model=List[SkillOut])
def list_skills(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Skill).filter(Skill.user_id == current_user.id).order_by(Skill.id.desc()).all()


@router.post("", response_model=SkillOut, status_code=status.HTTP_201_CREATED)
def add_skill(payload: SkillCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    clean_name = sanitize_text(payload.name, 120)
    existing = (
        db.query(Skill)
        .filter(Skill.user_id == current_user.id)
        .all()
    )
    for row in existing:
        if row.name.lower() == clean_name.lower():
            row.category = payload.category
            row.proficiency = payload.proficiency
            db.commit()
            db.refresh(row)
            return row

    skill = Skill(
        user_id=current_user.id,
        name=clean_name,
        category=payload.category,
        proficiency=payload.proficiency,
        source="manual",
    )
    db.add(skill)
    db.commit()
    db.refresh(skill)
    return skill


@router.delete("/{skill_id}")
def delete_skill(skill_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    skill = db.query(Skill).filter(Skill.id == skill_id, Skill.user_id == current_user.id).first()
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found.")
    db.delete(skill)
    db.commit()
    return {"message": "Skill removed."}


@router.post("/analyze-gap", response_model=LearningRoadmapOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(enforce_ai_rate_limit)])
def create_skill_gap_roadmap(
    payload: SkillGapRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.current_skills is not None:
        current_skills = payload.current_skills
    else:
        db_skills = [s.name for s in db.query(Skill).filter(Skill.user_id == current_user.id).all()]
        resume = (
            db.query(Resume)
            .filter(Resume.user_id == current_user.id)
            .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
            .first()
        )
        resume_skills = (resume.parsed_data or {}).get("skills", []) if resume else []
        current_skills = list(dict.fromkeys(db_skills + resume_skills))

    ai_cfg = db.query(UserAISettings).filter(UserAISettings.user_id == current_user.id).first()
    result = analyze_skill_gap_and_roadmap(
        target_role=sanitize_text(payload.target_role, 255),
        existing_skills=current_skills,
        experience_level=payload.experience_level,
        user_settings=ai_cfg,
        db=db,
    )

    roadmap = LearningRoadmap(
        user_id=current_user.id,
        target_role=result["target_role"],
        existing_skills=result["existing_skills"],
        missing_skills=result["missing_skills"],
        high_priority_skills=result["high_priority_skills"],
        recommended_technical_skills=result["recommended_technical_skills"],
        recommended_soft_skills=result["recommended_soft_skills"],
        weekly_goals=result["weekly_goals"],
        project_recommendations=result["project_recommendations"],
        roadmap_summary=result["roadmap_summary"],
        progress_percentage=0.0,
        provider_used=result["provider_used"],
    )
    db.add(roadmap)
    db.flush()

    for t in result["daily_tasks"]:
        db.add(
            LearningTask(
                roadmap_id=roadmap.id,
                day_number=t["day_number"],
                week_number=t["week_number"],
                title=t["title"],
                description=t["description"],
                task_type=t["task_type"],
                practice_assignment=t["practice_assignment"],
                is_completed=False,
            )
        )

    db.commit()
    db.refresh(roadmap)
    return roadmap


@router.get("/roadmaps", response_model=List[LearningRoadmapOut])
def list_roadmaps(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(LearningRoadmap)
        .filter(LearningRoadmap.user_id == current_user.id)
        .order_by(LearningRoadmap.created_at.desc())
        .all()
    )


@router.patch("/tasks/{task_id}/toggle", response_model=LearningRoadmapOut)
def toggle_learning_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = (
        db.query(LearningTask)
        .join(LearningRoadmap, LearningTask.roadmap_id == LearningRoadmap.id)
        .filter(LearningTask.id == task_id, LearningRoadmap.user_id == current_user.id)
        .first()
    )
    if not task:
        raise HTTPException(status_code=404, detail="Learning task not found.")

    task.is_completed = not task.is_completed
    task.completed_at = datetime.now(timezone.utc) if task.is_completed else None
    db.flush()

    roadmap = db.query(LearningRoadmap).filter(LearningRoadmap.id == task.roadmap_id).first()
    total = len(roadmap.tasks)
    done = sum(1 for t in roadmap.tasks if t.is_completed)
    roadmap.progress_percentage = round((done / max(1, total)) * 100.0, 1)
    db.commit()
    db.refresh(roadmap)
    return roadmap
