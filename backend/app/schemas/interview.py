from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class InterviewStartRequest(BaseModel):
    job_role: str = Field(..., min_length=2, max_length=255)
    experience_level: str = Field(default="Fresher / Entry-Level", max_length=64)
    interview_type: str = Field(
        default="Technical",
        pattern="^(Technical|HR|Behavioral|SQL|Python|Data Analytics|Machine Learning)$",
    )
    difficulty_level: str = Field(default="Medium", pattern="^(Easy|Medium|Hard)$")
    question_count: int = Field(default=5, ge=3, le=8)


class InterviewAnswerSubmit(BaseModel):
    question_number: int = Field(..., ge=1, le=20)
    user_answer: str = Field(..., min_length=5, max_length=8000)


class InterviewAnswerOut(BaseModel):
    id: int
    question_number: int
    question_text: str
    user_answer: str
    technical_accuracy: float
    communication_score: float
    relevance_score: float
    confidence_score: float
    completeness_score: float
    overall_question_score: float
    strengths: List[str]
    weaknesses: List[str]
    improved_answer: str
    follow_up_question: str
    created_at: datetime

    model_config = {"from_attributes": True}


class InterviewSessionOut(BaseModel):
    id: int
    job_role: str
    experience_level: str
    interview_type: str
    difficulty_level: str
    status: str
    questions: List[str]
    overall_score: float
    performance_report: Dict[str, Any]
    provider_used: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    answers: List[InterviewAnswerOut] = []

    model_config = {"from_attributes": True}
