from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class SkillCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    category: str = Field(default="Technical", pattern="^(Technical|Soft|Tool|Domain)$")
    proficiency: str = Field(default="Intermediate", pattern="^(Beginner|Intermediate|Advanced)$")


class SkillOut(BaseModel):
    id: int
    name: str
    category: str
    proficiency: str
    source: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SkillGapRequest(BaseModel):
    target_role: str = Field(..., min_length=2, max_length=255)
    current_skills: Optional[List[str]] = None
    experience_level: str = "Fresher / Entry-Level"


class LearningTaskOut(BaseModel):
    id: int
    day_number: int
    week_number: int
    title: str
    description: str
    task_type: str
    practice_assignment: str
    is_completed: bool
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class LearningRoadmapOut(BaseModel):
    id: int
    target_role: str
    existing_skills: List[str]
    missing_skills: List[str]
    high_priority_skills: List[str]
    recommended_technical_skills: List[str]
    recommended_soft_skills: List[str]
    weekly_goals: List[str]
    project_recommendations: List[str]
    roadmap_summary: str
    progress_percentage: float
    provider_used: str
    created_at: datetime
    tasks: List[LearningTaskOut] = []

    model_config = {"from_attributes": True}
