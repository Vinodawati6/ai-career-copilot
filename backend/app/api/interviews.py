from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.rate_limiter import enforce_ai_rate_limit
from app.core.security import get_current_user, sanitize_text
from app.database.session import get_db
from app.models import InterviewAnswer, InterviewSession, Resume, User, UserAISettings
from app.schemas.interview import (
    InterviewAnswerOut,
    InterviewAnswerSubmit,
    InterviewSessionOut,
    InterviewStartRequest,
)
from app.services.interview_engine import (
    compile_performance_report,
    evaluate_interview_answer,
    generate_interview_questions,
)

router = APIRouter(prefix="/interviews", tags=["AI Mock Interview"])


@router.post("/start", response_model=InterviewSessionOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(enforce_ai_rate_limit)])
def start_interview(
    payload: InterviewStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
        .first()
    )
    cand_ctx = ""
    if resume and resume.parsed_data:
        skills = ", ".join(resume.parsed_data.get("skills", [])[:10])
        cand_ctx = f"Skills: {skills}"

    ai_cfg = db.query(UserAISettings).filter(UserAISettings.user_id == current_user.id).first()
    q_res = generate_interview_questions(
        job_role=sanitize_text(payload.job_role, 255),
        experience_level=payload.experience_level,
        interview_type=payload.interview_type,
        difficulty_level=payload.difficulty_level,
        candidate_context=cand_ctx,
        count=payload.question_count,
        user_settings=ai_cfg,
        db=db,
    )

    session = InterviewSession(
        user_id=current_user.id,
        job_role=sanitize_text(payload.job_role, 255),
        experience_level=payload.experience_level,
        interview_type=payload.interview_type,
        difficulty_level=payload.difficulty_level,
        status="active",
        questions=q_res["questions"],
        provider_used=q_res["provider_used"],
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.get("", response_model=List[InterviewSessionOut])
def list_interviews(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(InterviewSession)
        .filter(InterviewSession.user_id == current_user.id)
        .order_by(InterviewSession.created_at.desc())
        .all()
    )


@router.get("/{session_id}", response_model=InterviewSessionOut)
def get_interview(session_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    return session


@router.post("/{session_id}/answer", response_model=InterviewAnswerOut, dependencies=[Depends(enforce_ai_rate_limit)])
def submit_answer(
    session_id: int,
    payload: InterviewAnswerSubmit,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    if payload.question_number < 1 or payload.question_number > len(session.questions):
        raise HTTPException(status_code=400, detail="Invalid question number for this session.")

    question_text = session.questions[payload.question_number - 1]
    clean_answer = sanitize_text(payload.user_answer, max_length=8000)

    ai_cfg = db.query(UserAISettings).filter(UserAISettings.user_id == current_user.id).first()
    ev = evaluate_interview_answer(
        job_role=session.job_role,
        experience_level=session.experience_level,
        interview_type=session.interview_type,
        difficulty_level=session.difficulty_level,
        question=question_text,
        answer=clean_answer,
        user_settings=ai_cfg,
        db=db,
    )

    existing_ans = (
        db.query(InterviewAnswer)
        .filter(
            InterviewAnswer.session_id == session.id,
            InterviewAnswer.question_number == payload.question_number,
        )
        .first()
    )
    if existing_ans:
        ans = existing_ans
        ans.user_answer = clean_answer
    else:
        ans = InterviewAnswer(
            session_id=session.id,
            question_number=payload.question_number,
            question_text=question_text,
            user_answer=clean_answer,
        )

    ans.technical_accuracy = ev["technical_accuracy"]
    ans.communication_score = ev["communication_score"]
    ans.relevance_score = ev["relevance_score"]
    ans.confidence_score = ev["confidence_score"]
    ans.completeness_score = ev["completeness_score"]
    ans.overall_question_score = ev["overall_question_score"]
    ans.strengths = ev["strengths"]
    ans.weaknesses = ev["weaknesses"]
    ans.improved_answer = ev["improved_answer"]
    ans.follow_up_question = ev["follow_up_question"]

    db.add(ans)
    db.flush()

    db.refresh(session)
    report = compile_performance_report(session.answers, session.job_role, session.interview_type)
    session.overall_score = report["overall_score"]
    session.performance_report = report
    if len(session.answers) >= len(session.questions):
        session.status = "completed"
        session.completed_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(ans)
    return ans


@router.post("/{session_id}/complete", response_model=InterviewSessionOut)
def complete_interview(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")

    report = compile_performance_report(session.answers, session.job_role, session.interview_type)
    session.overall_score = report["overall_score"]
    session.performance_report = report
    session.status = "completed"
    session.completed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(session)
    return session


@router.delete("/{session_id}")
def delete_interview(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    db.delete(session)
    db.commit()
    return {"message": "Interview session deleted."}
