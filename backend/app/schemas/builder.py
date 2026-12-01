from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ResumeContentSchema(BaseModel):
    full_name: str = ""
    headline: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    links: str = ""
    summary: str = ""
    skills: List[str] = []
    experience: List[str] = []
    projects: List[str] = []
    education: List[str] = []
    certifications: List[str] = []


class GeneratedResumeCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    target_role: str = Field(default="", max_length=255)
    template_name: str = Field(default="modern_ats", pattern="^(modern_ats|executive_classic|technical_minimal)$")
    content_json: ResumeContentSchema


class GeneratedResumeOut(BaseModel):
    id: int
    title: str
    target_role: str
    template_name: str
    content_json: Dict[str, Any]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TailorRequest(BaseModel):
    target_role: str = Field(..., min_length=2, max_length=255)
    job_description: str = Field(default="", max_length=15000)
    content_json: ResumeContentSchema


class CoverLetterRequest(BaseModel):
    job_title: str = Field(..., min_length=2, max_length=255)
    company_name: str = Field(..., min_length=1, max_length=255)
    job_description: str = Field(default="", max_length=15000)


class CoverLetterOut(BaseModel):
    id: int
    job_title: str
    company_name: str
    content: str
    provider_used: str
    created_at: datetime

    model_config = {"from_attributes": True}
