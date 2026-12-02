from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class ProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    headline: Optional[str] = Field(None, max_length=255)
    location: Optional[str] = Field(None, max_length=255)
    experience_level: Optional[str] = Field(None, max_length=64)
    years_of_experience: Optional[int] = Field(None, ge=0, le=50)
    education: Optional[str] = Field(None, max_length=500)
    target_roles: Optional[List[str]] = None
    career_interests: Optional[List[str]] = None
    preferred_locations: Optional[List[str]] = None
    expected_salary: Optional[str] = Field(None, max_length=120)
    work_preference: Optional[str] = Field(None, max_length=64)
    bio: Optional[str] = Field(None, max_length=3000)
    linkedin_url: Optional[str] = Field(None, max_length=500)
    apna_url: Optional[str] = Field(None, max_length=500)
    github_url: Optional[str] = Field(None, max_length=500)
    portfolio_url: Optional[str] = Field(None, max_length=500)


class ProfileOut(BaseModel):
    id: int
    user_id: int
    full_name: str = ""
    email: str = ""
    headline: str = ""
    location: str = ""
    experience_level: str = ""
    years_of_experience: int = 0
    education: str = ""
    target_roles: List[str] = []
    career_interests: List[str] = []
    preferred_locations: List[str] = []
    expected_salary: str = ""
    work_preference: str = "Any"
    bio: str = ""
    linkedin_url: str = ""
    apna_url: str = ""
    github_url: str = ""
    portfolio_url: str = ""
    updated_at: datetime


class AISettingsUpdate(BaseModel):
    preferred_provider: Optional[str] = Field(None, pattern="^(auto|gemini|openai|demo)$")
    gemini_api_key: Optional[str] = Field(None, max_length=512)
    gemini_model: Optional[str] = Field(None, max_length=128)
    openai_api_key: Optional[str] = Field(None, max_length=512)
    openai_base_url: Optional[str] = Field(None, max_length=512)
    openai_model: Optional[str] = Field(None, max_length=128)
    clear_gemini_key: bool = False
    clear_openai_key: bool = False


class AISettingsOut(BaseModel):
    preferred_provider: str
    active_provider: str
    is_demo_mode: bool
    has_gemini_key: bool
    gemini_key_masked: Optional[str] = None
    gemini_model: str
    has_openai_key: bool
    openai_key_masked: Optional[str] = None
    openai_base_url: str
    openai_model: str
    total_tokens_used: int
    embedding_engine: str


class AITestRequest(BaseModel):
    provider: str = Field(..., pattern="^(gemini|openai|demo)$")
