from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ResumeTextCreate(BaseModel):
    title: str = Field(default="Uploaded Resume", min_length=1, max_length=255)
    raw_text: str = Field(..., min_length=50, max_length=60000)
    target_role: str = Field(default="", max_length=255)


class ResumeAnalysisOut(BaseModel):
    id: int
    resume_id: int
    ats_score_estimate: float
    is_estimate_disclaimer: str
    section_scores: Dict[str, float]
    strengths: List[str]
    weaknesses: List[str]
    missing_keywords: List[str]
    recommendations: List[str]
    rewritten_summary: str
    suggested_bullets: List[str]
    grammar_clarity_feedback: str
    provider_used: str
    tokens_used: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ResumeOut(BaseModel):
    id: int
    title: str
    filename: str
    file_type: str
    raw_text: str
    parsed_data: Dict[str, Any]
    is_primary: bool
    created_at: datetime
    latest_analysis: Optional[ResumeAnalysisOut] = None

    model_config = {"from_attributes": True}
