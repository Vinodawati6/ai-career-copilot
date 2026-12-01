from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

VALID_STATUSES = "^(Wishlist|Applied|Assessment|Interview|Offer|Rejected)$"


class ApplicationCreate(BaseModel):
    company_name: str = Field(..., min_length=1, max_length=255)
    job_title: str = Field(..., min_length=1, max_length=255)
    location: str = Field(default="", max_length=255)
    salary_range: str = Field(default="", max_length=120)
    job_url: str = Field(default="", max_length=500)
    status: str = Field(default="Applied", pattern=VALID_STATUSES)
    applied_date: str = Field(default="", max_length=32)
    interview_date: str = Field(default="", max_length=32)
    follow_up_date: str = Field(default="", max_length=32)
    notes: str = Field(default="", max_length=5000)


class ApplicationUpdate(BaseModel):
    company_name: Optional[str] = Field(None, min_length=1, max_length=255)
    job_title: Optional[str] = Field(None, min_length=1, max_length=255)
    location: Optional[str] = Field(None, max_length=255)
    salary_range: Optional[str] = Field(None, max_length=120)
    job_url: Optional[str] = Field(None, max_length=500)
    status: Optional[str] = Field(None, pattern=VALID_STATUSES)
    applied_date: Optional[str] = Field(None, max_length=32)
    interview_date: Optional[str] = Field(None, max_length=32)
    follow_up_date: Optional[str] = Field(None, max_length=32)
    notes: Optional[str] = Field(None, max_length=5000)


class ApplicationOut(BaseModel):
    id: int
    company_name: str
    job_title: str
    location: str
    salary_range: str
    job_url: str
    status: str
    applied_date: str
    interview_date: str
    follow_up_date: str
    notes: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
