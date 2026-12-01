from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class JobDescription(Base):
    __tablename__ = "job_descriptions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title = Column(String(255), nullable=False)
    company = Column(String(255), default="")
    raw_text = Column(Text, nullable=False)
    parsed_requirements = Column(JSON, default=dict, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="job_descriptions")
    matches = relationship("JobMatch", back_populates="job_description", cascade="all, delete-orphan")


class JobMatch(Base):
    __tablename__ = "job_matches"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="CASCADE"), index=True, nullable=False)
    job_description_id = Column(Integer, ForeignKey("job_descriptions.id", ondelete="CASCADE"), index=True, nullable=False)
    overall_match = Column(Float, nullable=False)
    skills_match = Column(Float, nullable=False)
    experience_match = Column(Float, nullable=False)
    education_match = Column(Float, nullable=False)
    keyword_match = Column(Float, nullable=False)
    semantic_similarity = Column(Float, default=0.0, nullable=False)
    matched_skills = Column(JSON, default=list, nullable=False)
    missing_skills = Column(JSON, default=list, nullable=False)
    important_keywords = Column(JSON, default=list, nullable=False)
    unsatisfied_requirements = Column(JSON, default=list, nullable=False)
    recommendations = Column(JSON, default=list, nullable=False)
    explanation = Column(Text, default="", nullable=False)
    provider_used = Column(String(64), default="demo", nullable=False)
    tokens_used = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="job_matches")
    resume = relationship("Resume", back_populates="job_matches")
    job_description = relationship("JobDescription", back_populates="matches")


class JobCatalogItem(Base):
    """Curated benchmark dataset or configured external API jobs."""
    __tablename__ = "job_catalog_items"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False, index=True)
    company = Column(String(255), nullable=False)
    location = Column(String(255), nullable=False)
    work_mode = Column(String(64), default="Hybrid", nullable=False)  # Remote | Hybrid | On-site
    experience_level = Column(String(64), default="Entry-Level", nullable=False)
    salary_range = Column(String(120), default="")
    required_skills = Column(JSON, default=list, nullable=False)
    description = Column(Text, nullable=False)
    apply_url = Column(String(500), default="")
    source = Column(String(120), default="Sample Benchmark Dataset", nullable=False)
    is_sample_data = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
