from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class JobMatchRequest(BaseModel):
    resume_id: Optional[int] = None
    job_title: str = Field(..., min_length=2, max_length=255)
    company: str = Field(default="", max_length=255)
    job_description: str = Field(..., min_length=40, max_length=40000)


class JobMatchOut(BaseModel):
    id: int
    resume_id: int
    job_description_id: int
    job_title: str = ""
    company: str = ""
    overall_match: float
    skills_match: float
    experience_match: float
    education_match: float
    keyword_match: float
    semantic_similarity: float
    matched_skills: List[str]
    missing_skills: List[str]
    important_keywords: List[str]
    unsatisfied_requirements: List[str]
    recommendations: List[str]
    explanation: str
    provider_used: str
    created_at: datetime


class JobDiscoveryRequest(BaseModel):
    target_role: str = ""
    preferred_location: str = ""
    experience_level: str = ""
    expected_salary: str = ""
    work_preference: str = ""
    skills: List[str] = []


class PortalLinksRequest(BaseModel):
    target_role: str = Field(default="", max_length=255)
    location: str = Field(default="", max_length=255)
    work_preference: str = Field(default="Any", max_length=64)
    experience_level: str = Field(default="", max_length=64)
    skills: List[str] = []


class QuickApplyPrepRequest(BaseModel):
    platform: str = Field(default="LinkedIn", pattern="^(LinkedIn|Apna|Other)$")
    resume_id: Optional[int] = None
    job_title: str = Field(..., min_length=2, max_length=255)
    company: str = Field(default="", max_length=255)
    location: str = Field(default="", max_length=255)
    job_url: str = Field(default="", max_length=500)
    job_description: str = Field(..., min_length=40, max_length=40000)
    log_application: bool = True
    application_status: str = Field(default="Applied", pattern="^(Wishlist|Applied)$")
