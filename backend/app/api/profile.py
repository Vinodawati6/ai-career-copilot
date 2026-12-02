from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai.embeddings import embedding_engine
from app.ai.llm_provider import llm_manager
from app.core.security import get_current_user, mask_secret, sanitize_text
from app.database.session import get_db
from app.models import User, UserAISettings, UserProfile
from app.schemas.profile import (
    AISettingsOut,
    AISettingsUpdate,
    AITestRequest,
    ProfileOut,
    ProfileUpdate,
)

router = APIRouter(prefix="/profile", tags=["Profile & Settings"])


def _get_or_create_profile(db: Session, user: User) -> UserProfile:
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if not profile:
        profile = UserProfile(user_id=user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


def _get_or_create_ai_settings(db: Session, user: User) -> UserAISettings:
    ai_cfg = db.query(UserAISettings).filter(UserAISettings.user_id == user.id).first()
    if not ai_cfg:
        ai_cfg = UserAISettings(user_id=user.id, preferred_provider="auto")
        db.add(ai_cfg)
        db.commit()
        db.refresh(ai_cfg)
    return ai_cfg


@router.get("", response_model=ProfileOut)
def get_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = _get_or_create_profile(db, current_user)
    return ProfileOut(
        id=profile.id,
        user_id=profile.user_id,
        full_name=current_user.full_name,
        email=current_user.email,
        headline=profile.headline or "",
        location=profile.location or "",
        experience_level=profile.experience_level or "Fresher / Entry-Level",
        years_of_experience=profile.years_of_experience or 0,
        education=profile.education or "",
        target_roles=profile.target_roles or [],
        career_interests=profile.career_interests or [],
        preferred_locations=profile.preferred_locations or [],
        expected_salary=profile.expected_salary or "",
        work_preference=profile.work_preference or "Any",
        bio=profile.bio or "",
        linkedin_url=profile.linkedin_url or "",
        apna_url=profile.apna_url or "",
        github_url=profile.github_url or "",
        portfolio_url=profile.portfolio_url or "",
        updated_at=profile.updated_at,
    )


@router.put("", response_model=ProfileOut)
def update_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_or_create_profile(db, current_user)
    data = payload.model_dump(exclude_unset=True)
    if "full_name" in data and data["full_name"]:
        current_user.full_name = sanitize_text(data.pop("full_name"), max_length=120)
        db.add(current_user)
    else:
        data.pop("full_name", None)

    for k, v in data.items():
        if isinstance(v, str):
            setattr(profile, k, sanitize_text(v, max_length=3000))
        else:
            setattr(profile, k, v)

    db.add(profile)
    db.commit()
    db.refresh(profile)
    return get_profile(current_user=current_user, db=db)


@router.get("/ai-settings", response_model=AISettingsOut)
def get_ai_settings(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ai_cfg = _get_or_create_ai_settings(db, current_user)
    resolved = llm_manager.resolve_config(ai_cfg)
    active = llm_manager.get_active_provider_name(ai_cfg)
    return AISettingsOut(
        preferred_provider=resolved["preferred"],
        active_provider=active,
        is_demo_mode=(active == "demo"),
        has_gemini_key=bool(resolved["gemini_key"]),
        gemini_key_masked=mask_secret(resolved["gemini_key"]),
        gemini_model=resolved["gemini_model"],
        has_openai_key=bool(resolved["openai_key"]),
        openai_key_masked=mask_secret(resolved["openai_key"]),
        openai_base_url=resolved["openai_base_url"],
        openai_model=resolved["openai_model"],
        total_tokens_used=ai_cfg.total_tokens_used or 0,
        embedding_engine=embedding_engine.engine_name,
    )


@router.put("/ai-settings", response_model=AISettingsOut)
def update_ai_settings(
    payload: AISettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ai_cfg = _get_or_create_ai_settings(db, current_user)
    data = payload.model_dump(exclude_unset=True)
    if data.pop("clear_gemini_key", False):
        ai_cfg.gemini_api_key = ""
    if data.pop("clear_openai_key", False):
        ai_cfg.openai_api_key = ""
    for k, v in data.items():
        if v is not None:
            setattr(ai_cfg, k, v.strip() if isinstance(v, str) else v)
    db.add(ai_cfg)
    db.commit()
    db.refresh(ai_cfg)
    return get_ai_settings(current_user=current_user, db=db)


@router.post("/ai-settings/test")
def test_ai_connection(
    payload: AITestRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ai_cfg = _get_or_create_ai_settings(db, current_user)
    return llm_manager.test_connection(payload.provider, ai_cfg)
