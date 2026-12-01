from typing import AsyncGenerator, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.ai.llm_provider import llm_manager
from app.ai.prompt_templates import CAREER_MENTOR_SYSTEM
from app.models import (
    JobApplication,
    LearningRoadmap,
    Resume,
    ResumeAnalysis,
    Skill,
    User,
    UserAISettings,
    UserProfile,
)


def build_candidate_context(db: Session, user: User) -> Dict[str, object]:
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    skills = db.query(Skill).filter(Skill.user_id == user.id).all()
    resume = (
        db.query(Resume)
        .filter(Resume.user_id == user.id)
        .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
        .first()
    )
    latest_analysis = None
    if resume:
        latest_analysis = (
            db.query(ResumeAnalysis)
            .filter(ResumeAnalysis.resume_id == resume.id)
            .order_by(ResumeAnalysis.created_at.desc())
            .first()
        )
    roadmap = (
        db.query(LearningRoadmap)
        .filter(LearningRoadmap.user_id == user.id)
        .order_by(LearningRoadmap.created_at.desc())
        .first()
    )
    apps = db.query(JobApplication).filter(JobApplication.user_id == user.id).all()

    skill_names = list(dict.fromkeys([s.name for s in skills] + (resume.parsed_data.get("skills", []) if resume else [])))
    target_roles = (profile.target_roles if profile and profile.target_roles else []) or []

    lines = [
        f"Name: {user.full_name}",
        f"Headline: {profile.headline if profile else ''}",
        f"Education: {profile.education if profile else ''}",
        f"Experience Level: {profile.experience_level if profile else 'Entry-Level'}",
        f"Target Roles: {', '.join(target_roles) if target_roles else 'Not specified yet'}",
        f"Career Interests: {', '.join(profile.career_interests or []) if profile else ''}",
        f"Verified Skills: {', '.join(skill_names) if skill_names else 'None recorded yet'}",
    ]
    if resume and resume.parsed_data:
        pd = resume.parsed_data
        if pd.get("projects"):
            lines.append(f"Projects: {' | '.join(pd['projects'][:4])}")
        if pd.get("experience"):
            lines.append(f"Experience: {' | '.join(pd['experience'][:4])}")
        if pd.get("certifications"):
            lines.append(f"Certifications: {', '.join(pd['certifications'][:4])}")
    if latest_analysis:
        lines.append(
            f"Latest Resume ATS Estimate: {latest_analysis.ats_score_estimate}/100; "
            f"Missing Keywords: {', '.join(latest_analysis.missing_keywords[:6])}"
        )
    if roadmap:
        lines.append(
            f"Active Learning Roadmap: {roadmap.target_role} ({roadmap.progress_percentage}% complete); "
            f"Missing Skills: {', '.join(roadmap.missing_skills[:5])}"
        )
    lines.append(f"Tracked Applications: {len(apps)}")

    return {
        "context_text": "\n".join(lines),
        "skill_names": skill_names,
        "target_roles": target_roles,
        "missing_keywords": latest_analysis.missing_keywords if latest_analysis else [],
        "ats_score": latest_analysis.ats_score_estimate if latest_analysis else None,
        "has_resume": resume is not None,
        "projects": resume.parsed_data.get("projects", []) if resume and resume.parsed_data else [],
        "experience": resume.parsed_data.get("experience", []) if resume and resume.parsed_data else [],
        "roadmap_role": roadmap.target_role if roadmap else None,
    }


def _demo_mentor_reply(user_message: str, ctx: Dict[str, object]) -> Tuple[str, List[str]]:
    msg = user_message.lower()
    skills = ctx["skill_names"][:8]
    skills_str = ", ".join(skills) if skills else "your foundational skills"
    roles = ctx["target_roles"] or ["Data Analyst / AI Engineer"]
    primary_role = roles[0]
    missing = ctx["missing_keywords"][:5]

    if any(k in msg for k in ["resume", "ats", "cv", "bullet", "improve"]):
        ats = ctx["ats_score"]
        ats_note = f"Your latest estimated ATS score is **{ats}/100**. " if ats is not None else "You haven't analyzed a resume yet — upload one in **Resume Analyzer** for a baseline estimate. "
        gap_note = f"Priority missing keywords detected in your resume include **{', '.join(missing)}**." if missing else ""
        reply = (
            f"### Resume Improvement Strategy (Grounded in Your Profile)\n\n"
            f"{ats_note}Based on your recorded skills (**{skills_str}**), here is how to strengthen your resume for **{primary_role}** without adding anything unverified:\n\n"
            f"1. **Lead with Impact**: Rewrite bullets using *Action Verb + Technical Tool + Measurable Outcome* based strictly on your existing projects.\n"
            f"2. **Targeted Keywords**: {gap_note or 'Ensure your top skills appear in both your Summary and Project descriptions.'}\n"
            f"3. **ATS Formatting**: Keep a clean single-column layout (you can export one directly from **AI Resume Builder**)."
        )
    elif any(k in msg for k in ["interview", "question", "prepare", "mock"]):
        reply = (
            f"### Interview Preparation Plan for {primary_role}\n\n"
            f"Given your verified background in **{skills_str}**, interviewers will likely probe:\n\n"
            f"- **Project Deep-Dives**: Be ready to explain architecture, trade-offs, and validation metrics for "
            f"{ctx['projects'][0] if ctx['projects'] else 'your flagship technical project'}.\n"
            f"- **Core Foundations**: Practice explaining core concepts in {skills[0] if skills else 'Python'} and {skills[1] if len(skills) > 1 else 'SQL'} clearly in under 90 seconds.\n"
            f"- **Behavioral Framing**: Prepare 3 STAR stories (Challenge, Action, Result) from your internships or academic team work.\n\n"
            f"Tip: Launch a timed session in **AI Mock Interview** to get 5-dimension scoring on your spoken or written answers."
        )
    elif any(k in msg for k in ["roadmap", "learn", "skill", "gap", "transition"]):
        missing_str = ", ".join(missing) if missing else "Advanced SQL, Cloud Deployment, and System Design"
        reply = (
            f"### Personalized Skill & Career Roadmap for {primary_role}\n\n"
            f"- **Your Current Foundation**: {skills_str}\n"
            f"- **High-Leverage Next Skills**: {missing_str}\n\n"
            f"**Recommended 4-Week Sequence**:\n"
            f"1. **Week 1**: Strengthen core fluency in your primary stack ({skills[0] if skills else 'Python/SQL'}).\n"
            f"2. **Week 2**: Bridge your highest-priority gap ({missing[0] if missing else 'BI/Analytics or ML Evaluation'}).\n"
            f"3. **Week 3-4**: Build and document one end-to-end portfolio project combining your existing skills with the new skill, then add it to GitHub.\n\n"
            f"Open **Skill Gap Analyzer** to generate and track a 30-day interactive checklist."
        )
    else:
        reply = (
            f"### Career Mentor Guidance — {primary_role}\n\n"
            f"Looking at your verified profile (**{skills_str}**"
            f"{', ATS estimate ' + str(ctx['ats_score']) + '/100' if ctx['ats_score'] is not None else ''}), "
            f"here are your highest-leverage next moves:\n\n"
            f"1. **Target Role Alignment**: Focus applications on **{', '.join(roles[:2])}** where your current stack gives you immediate credibility.\n"
            f"2. **Close Key Gaps**: {('Build hands-on proof in: ' + ', '.join(missing[:3])) if missing else 'Match your resume against 2-3 target job descriptions in Job Matcher.'}\n"
            f"3. **Interview Readiness**: Practice explaining your actual projects clearly using measurable outcomes.\n\n"
            f"*Note: Running in deterministic Demo Mode (configure a Gemini or OpenAI-compatible API key in Settings for live generative mentoring).*"
        )

    suggestions = [
        f"How can I tailor my resume for {primary_role} without inventing experience?",
        "What portfolio project should I build next based on my current skills?",
        f"Quiz me on 3 realistic interview questions for {primary_role}.",
    ]
    return reply, suggestions


def generate_chat_reply(
    db: Session,
    user: User,
    user_message: str,
    history: List[Dict[str, str]],
    user_settings: Optional[UserAISettings] = None,
) -> Dict[str, object]:
    ctx = build_candidate_context(db, user)
    system_prompt = CAREER_MENTOR_SYSTEM.format(candidate_context=ctx["context_text"])

    llm_res = llm_manager.generate(
        system_prompt=system_prompt,
        user_prompt=user_message,
        user_settings=user_settings,
        db=db,
        expect_json=False,
        temperature=0.45,
        history=history,
    )

    roles = ctx["target_roles"] or ["my target role"]
    suggestions = [
        f"What are the biggest gaps in my profile for {roles[0]}?",
        "Rewrite one of my existing project bullets to be more ATS-friendly.",
        "Give me a 2-week interview prep checklist based on my skills.",
    ]

    if llm_res:
        return {
            "content": llm_res.content,
            "suggested_questions": suggestions,
            "provider_used": f"{llm_res.provider_used}:{llm_res.model_used}",
            "tokens_used": llm_res.tokens_used,
            "is_demo_mode": False,
        }

    demo_reply, demo_suggestions = _demo_mentor_reply(user_message, ctx)
    return {
        "content": demo_reply,
        "suggested_questions": demo_suggestions,
        "provider_used": "demo-grounded-mentor",
        "tokens_used": 0,
        "is_demo_mode": True,
    }


async def stream_chat_reply(
    db: Session,
    user: User,
    messages: List[Dict[str, str]],
    user_settings: Optional[UserAISettings] = None,
) -> AsyncGenerator[Tuple[str, str], None]:
    ctx = build_candidate_context(db, user)
    system_prompt = CAREER_MENTOR_SYSTEM.format(candidate_context=ctx["context_text"])

    fell_back = False
    async for ev_type, payload in llm_manager.stream_chat(system_prompt, messages, user_settings):
        if ev_type == "fallback":
            fell_back = True
            break
        yield (ev_type, payload)

    if fell_back:
        last_user = messages[-1]["content"] if messages else ""
        demo_reply, _ = _demo_mentor_reply(last_user, ctx)
        # Stream smoothly in small chunks for responsive UI UX
        words = demo_reply.split(" ")
        chunk = []
        for w in words:
            chunk.append(w)
            if len(chunk) >= 6:
                yield ("delta", " ".join(chunk) + " ")
                chunk = []
        if chunk:
            yield ("delta", " ".join(chunk))
        yield ("provider", "demo-grounded-mentor")
