from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Skill(Base):
    __tablename__ = "skills"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    name = Column(String(120), nullable=False)
    category = Column(String(64), default="Technical", nullable=False)  # Technical | Soft | Tool | Domain
    proficiency = Column(String(64), default="Intermediate", nullable=False)  # Beginner | Intermediate | Advanced
    source = Column(String(64), default="manual", nullable=False)  # manual | resume
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="skills")


class LearningRoadmap(Base):
    __tablename__ = "learning_roadmaps"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    target_role = Column(String(255), nullable=False)
    existing_skills = Column(JSON, default=list, nullable=False)
    missing_skills = Column(JSON, default=list, nullable=False)
    high_priority_skills = Column(JSON, default=list, nullable=False)
    recommended_technical_skills = Column(JSON, default=list, nullable=False)
    recommended_soft_skills = Column(JSON, default=list, nullable=False)
    weekly_goals = Column(JSON, default=list, nullable=False)
    project_recommendations = Column(JSON, default=list, nullable=False)
    roadmap_summary = Column(Text, default="", nullable=False)
    progress_percentage = Column(Float, default=0.0, nullable=False)
    provider_used = Column(String(64), default="demo", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="roadmaps")
    tasks = relationship("LearningTask", back_populates="roadmap", cascade="all, delete-orphan", order_by="LearningTask.day_number")


class LearningTask(Base):
    __tablename__ = "learning_tasks"

    id = Column(Integer, primary_key=True, index=True)
    roadmap_id = Column(Integer, ForeignKey("learning_roadmaps.id", ondelete="CASCADE"), index=True, nullable=False)
    day_number = Column(Integer, nullable=False)
    week_number = Column(Integer, nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    task_type = Column(String(64), default="learn", nullable=False)  # learn | practice | project
    practice_assignment = Column(Text, default="", nullable=False)
    is_completed = Column(Boolean, default=False, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    roadmap = relationship("LearningRoadmap", back_populates="tasks")
