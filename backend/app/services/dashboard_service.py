from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.models import (
    InterviewSession,
    JobApplication,
    JobDescription,
    JobMatch,
    LearningRoadmap,
    Resume,
    ResumeAnalysis,
    Skill,
    User,
    UserProfile,
)


def compute_dashboard_metrics(db: Session, user: User) -> Dict[str, Any]:
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    resumes = db.query(Resume).filter(Resume.user_id == user.id).all()
    latest_analysis = (
        db.query(ResumeAnalysis)
        .filter(ResumeAnalysis.user_id == user.id)
        .order_by(ResumeAnalysis.created_at.desc())
        .first()
    )
    job_match_rows = (
        db.query(JobMatch, JobDescription)
        .join(JobDescription, JobMatch.job_description_id == JobDescription.id)
        .filter(JobMatch.user_id == user.id)
        .order_by(JobMatch.created_at.asc())
        .all()
    )
    job_matches = [m for m, _jd in job_match_rows]
    skills = db.query(Skill).filter(Skill.user_id == user.id).all()
    roadmaps = (
        db.query(LearningRoadmap)
        .filter(LearningRoadmap.user_id == user.id)
        .order_by(LearningRoadmap.created_at.desc())
        .all()
    )
    interviews = (
        db.query(InterviewSession)
        .filter(InterviewSession.user_id == user.id)
        .order_by(InterviewSession.created_at.desc())
        .all()
    )
    applications = db.query(JobApplication).filter(JobApplication.user_id == user.id).all()

    latest_ats_score = round(latest_analysis.ats_score_estimate, 1) if latest_analysis else None
    avg_job_match = (
        round(sum(m.overall_match for m in job_matches) / len(job_matches), 1)
        if job_matches
        else None
    )

    active_roadmap = roadmaps[0] if roadmaps else None
    learning_progress = round(active_roadmap.progress_percentage, 1) if active_roadmap else 0.0

    # Skill completion %: if roadmap exists, ratio of existing vs (existing + missing); else based on recorded skills count
    if active_roadmap:
        total_req = len(active_roadmap.existing_skills or []) + len(active_roadmap.missing_skills or [])
        skill_completion_pct = round((len(active_roadmap.existing_skills or []) / max(1, total_req)) * 100.0, 1)
    else:
        skill_completion_pct = round(min(100.0, len(skills) * 10.0), 1)

    completed_interviews = [i for i in interviews if i.overall_score and i.overall_score > 0]
    interview_performance = (
        round(sum(i.overall_score for i in completed_interviews) / len(completed_interviews), 1)
        if completed_interviews
        else None
    )

    total_apps = len(applications)
    status_counts = Counter(a.status for a in applications)
    interview_stage_count = status_counts.get("Interview", 0) + status_counts.get("Offer", 0)
    applied_or_further = sum(
        status_counts.get(s, 0) for s in ["Applied", "Assessment", "Interview", "Offer", "Rejected"]
    )
    conversion_rate = (
        round((interview_stage_count / applied_or_further) * 100.0, 1)
        if applied_or_further > 0
        else 0.0
    )

    # Weekly application trend (last 4 weeks)
    now = datetime.now(timezone.utc)
    weekly_trends: List[Dict[str, Any]] = []
    for wk_offset in range(3, -1, -1):
        wk_start = now - timedelta(days=(wk_offset + 1) * 7)
        wk_end = now - timedelta(days=wk_offset * 7)
        count = sum(
            1
            for a in applications
            if a.created_at
            and wk_start <= (a.created_at if a.created_at.tzinfo else a.created_at.replace(tzinfo=timezone.utc)) < wk_end
        )
        weekly_trends.append({"week": f"W-{wk_offset}" if wk_offset > 0 else "This Week", "applications": count})

    # Career Readiness Score computed transparently from real user signals
    components = [
        (latest_ats_score if latest_ats_score is not None else 0.0) * 0.30,
        (avg_job_match if avg_job_match is not None else (skill_completion_pct * 0.8)) * 0.20,
        skill_completion_pct * 0.20,
        (interview_performance if interview_performance is not None else 0.0) * 0.20,
        (100.0 if (profile and profile.target_roles and resumes) else 45.0 if (profile or resumes) else 15.0) * 0.10,
    ]
    career_readiness_score = round(min(100.0, sum(components)), 1)

    next_actions: List[Dict[str, str]] = []
    if not resumes:
        next_actions.append({"title": "Upload & Analyze Your Resume", "description": "Upload a PDF or DOCX resume to compute your baseline ATS estimate and extract skills.", "route": "/resume-analyzer"})
    elif latest_analysis and latest_analysis.ats_score_estimate < 80:
        next_actions.append({"title": "Boost Your ATS Estimate", "description": f"Current estimate is {latest_ats_score}/100. Address missing keywords like {', '.join((latest_analysis.missing_keywords or [])[:3])}.", "route": "/resume-analyzer"})

    if not job_matches:
        next_actions.append({"title": "Run a Job Description Match", "description": "Paste a target job description to inspect semantic and keyword alignment.", "route": "/job-matcher"})
    if not active_roadmap:
        next_actions.append({"title": "Generate a 30-Day Skill Roadmap", "description": "Compare your current skills against your target role to get weekly goals and projects.", "route": "/skill-gap"})
    elif learning_progress < 100:
        next_actions.append({"title": f"Continue '{active_roadmap.target_role}' Roadmap", "description": f"You are {learning_progress}% through your 30-day learning plan.", "route": "/skill-gap"})

    if not completed_interviews:
        next_actions.append({"title": "Complete an AI Mock Interview", "description": "Practice Technical or Behavioral questions and receive 5-dimension AI scoring.", "route": "/mock-interview"})
    if total_apps == 0:
        next_actions.append({"title": "Log Your Target Applications", "description": "Track companies, interview dates, and conversion metrics in Application Tracker.", "route": "/applications"})

    section_breakdown = [
        {"metric": "ATS Estimate", "score": latest_ats_score or 0},
        {"metric": "Skill Fit", "score": skill_completion_pct},
        {"metric": "Job Match", "score": avg_job_match or 0},
        {"metric": "Interview", "score": interview_performance or 0},
        {"metric": "Learning", "score": learning_progress},
    ]

    recent_job_matches = [
        {
            "job_title": (jd.title or "Target Role")[:24],
            "overall_match": round(m.overall_match, 1),
            "skills_match": round(m.skills_match, 1),
            "semantic_similarity": round(m.semantic_similarity, 1),
        }
        for m, jd in job_match_rows[-6:]
    ]
    interview_score_trend = [
        {
            "session": f"{i.interview_type[:10]} #{idx + 1}",
            "score": round(i.overall_score, 1),
        }
        for idx, i in enumerate(reversed(completed_interviews[:6]))
    ]

    return {
        "career_readiness_score": career_readiness_score,
        "latest_ats_score": latest_ats_score,
        "average_job_match": avg_job_match,
        "skill_completion_pct": skill_completion_pct,
        "total_applications": total_apps,
        "offers_received": status_counts.get("Offer", 0),
        "interview_conversion_rate": conversion_rate,
        "interview_performance": interview_performance,
        "total_interviews": len(interviews),
        "learning_progress": learning_progress,
        "total_resumes": len(resumes),
        "total_skills": len(skills),
        "application_status_breakdown": [
            {"status": st, "count": status_counts.get(st, 0)}
            for st in ["Wishlist", "Applied", "Assessment", "Interview", "Offer", "Rejected"]
        ],
        "weekly_application_trends": weekly_trends,
        "readiness_radar": section_breakdown,
        "recent_job_matches": recent_job_matches,
        "interview_score_trend": interview_score_trend,
        "recommended_next_actions": next_actions[:5],
    }
