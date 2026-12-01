from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    job_role = Column(String(255), nullable=False)
    experience_level = Column(String(64), nullable=False)
    interview_type = Column(String(64), nullable=False)  # Technical | HR | Behavioral | SQL | Python | Data Analytics | Machine Learning
    difficulty_level = Column(String(64), nullable=False)  # Easy | Medium | Hard
    status = Column(String(32), default="active", nullable=False)  # active | completed
    questions = Column(JSON, default=list, nullable=False)
    overall_score = Column(Float, default=0.0, nullable=False)
    performance_report = Column(JSON, default=dict, nullable=False)
    provider_used = Column(String(64), default="demo", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="interview_sessions")
    answers = relationship("InterviewAnswer", back_populates="session", cascade="all, delete-orphan", order_by="InterviewAnswer.question_number")


class InterviewAnswer(Base):
    __tablename__ = "interview_answers"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("interview_sessions.id", ondelete="CASCADE"), index=True, nullable=False)
    question_number = Column(Integer, nullable=False)
    question_text = Column(Text, nullable=False)
    user_answer = Column(Text, nullable=False)
    technical_accuracy = Column(Float, default=0.0, nullable=False)
    communication_score = Column(Float, default=0.0, nullable=False)
    relevance_score = Column(Float, default=0.0, nullable=False)
    confidence_score = Column(Float, default=0.0, nullable=False)
    completeness_score = Column(Float, default=0.0, nullable=False)
    overall_question_score = Column(Float, default=0.0, nullable=False)
    strengths = Column(JSON, default=list, nullable=False)
    weaknesses = Column(JSON, default=list, nullable=False)
    improved_answer = Column(Text, default="", nullable=False)
    follow_up_question = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    session = relationship("InterviewSession", back_populates="answers")
