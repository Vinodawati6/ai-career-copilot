from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.ai.llm_provider import llm_manager
from app.ai.prompt_templates import SKILL_GAP_SYSTEM, SKILL_GAP_USER
from app.models.user import UserAISettings

ROLE_BENCHMARKS: Dict[str, Dict[str, List[str]]] = {
    "data analyst": {
        "technical": ["Python", "SQL", "Excel", "Power BI", "Tableau", "Statistics", "Pandas", "Data Cleaning", "A/B Testing", "Advanced SQL"],
        "soft": ["Stakeholder Communication", "Data Storytelling", "Structured Problem Solving"],
        "projects": [
            "SaaS Customer Cohort & Churn Dashboard (SQL + Power BI with DAX measures)",
            "E-Commerce Funnel & A/B Test Evaluation Report (Python + Hypothesis Testing)",
        ],
    },
    "ai engineer": {
        "technical": ["Python", "Machine Learning", "LLMs", "RAG", "FastAPI", "Prompt Engineering", "Vector Databases", "Hugging Face", "Docker", "Git"],
        "soft": ["System Trade-off Communication", "Rapid Experimentation", "Technical Documentation"],
        "projects": [
            "Production RAG Document Assistant with FastAPI, Vector Search, and Evaluation Metrics",
            "Multi-Provider LLM Evaluation & Structured Extraction Service with Docker",
        ],
    },
    "machine learning engineer": {
        "technical": ["Python", "Scikit-learn", "PyTorch", "SQL", "Feature Engineering", "MLOps", "FastAPI", "Docker", "Statistics", "Git"],
        "soft": ["Cross-Functional Collaboration", "Experimental Rigor", "Model Risk Communication"],
        "projects": [
            "End-to-End Tabular Classification Pipeline with Drift Monitoring & FastAPI Serving",
            "NLP Semantic Matching & Ranking Microservice using Transformers",
        ],
    },
    "python backend developer": {
        "technical": ["Python", "FastAPI", "PostgreSQL", "SQLAlchemy", "REST APIs", "JWT", "Pytest", "Docker", "Redis", "Git"],
        "soft": ["API Design Empathy", "Code Review Communication", "Debugging Ownership"],
        "projects": [
            "Multi-Tenant SaaS REST API with FastAPI, Alembic Migrations, JWT Auth, and Pytest Suite",
            "Asynchronous Background Task Queue & Rate-Limited Analytics Service",
        ],
    },
    "full stack developer": {
        "technical": ["React", "TypeScript", "Tailwind CSS", "JavaScript", "Python", "FastAPI", "PostgreSQL", "REST APIs", "Git", "Docker"],
        "soft": ["Product Thinking", "UX Collaboration", "End-to-End Ownership"],
        "projects": [
            "Interactive Analytics SaaS Dashboard in React + TypeScript + FastAPI",
            "Real-Time Collaborative Workspace with Role-Based Access Control",
        ],
    },
}


def _match_benchmark(target_role: str) -> Dict[str, List[str]]:
    lower = target_role.lower()
    for key, bench in ROLE_BENCHMARKS.items():
        if key in lower or any(w in lower for w in key.split()):
            return bench
    return ROLE_BENCHMARKS["ai engineer"]


def _build_demo_tasks(target_role: str, missing_skills: List[str], existing_skills: List[str]) -> List[Dict[str, Any]]:
    focus = missing_skills[:4] if missing_skills else ["System Design", "Testing", "Portfolio Polish", "Interview Prep"]
    while len(focus) < 4:
        focus.append(f"{target_role} Applied Practice")

    s1, s2, s3, s4 = focus[0], focus[1], focus[2], focus[3]
    anchor = existing_skills[0] if existing_skills else "Python"

    return [
        {"day_number": 1, "week_number": 1, "title": f"{s1} Core Foundations", "description": f"Study core concepts, syntax, and patterns for {s1} in {target_role} workflows.", "task_type": "learn", "practice_assignment": f"Write concise notes and 5 small examples using {s1}."},
        {"day_number": 3, "week_number": 1, "title": f"Hands-on {s1} Drills", "description": f"Solve practical exercises combining {s1} with your existing {anchor} skills.", "task_type": "practice", "practice_assignment": f"Complete 3 realistic problem sets applying {s1}."},
        {"day_number": 6, "week_number": 1, "title": f"Week 1 Mini-Deliverable ({s1})", "description": f"Build a focused mini-script or dashboard module demonstrating {s1}.", "task_type": "project", "practice_assignment": f"Push a clean README and reproducible {s1} demo to GitHub."},
        {"day_number": 8, "week_number": 2, "title": f"{s2} Concepts & Best Practices", "description": f"Learn industry standards and common pitfalls in {s2}.", "task_type": "learn", "practice_assignment": f"Summarize key {s2} patterns and edge cases."},
        {"day_number": 11, "week_number": 2, "title": f"Applied {s2} Lab", "description": f"Apply {s2} to a realistic public dataset or API scenario.", "task_type": "practice", "practice_assignment": f"Implement and validate a complete {s2} workflow."},
        {"day_number": 14, "week_number": 2, "title": f"Week 2 Integration Check", "description": f"Combine {s1} and {s2} into one cohesive workflow.", "task_type": "project", "practice_assignment": f"Write automated checks or validation metrics for your {s2} work."},
        {"day_number": 15, "week_number": 3, "title": f"{s3} Architecture & Tooling", "description": f"Understand how {s3} fits into production {target_role} systems.", "task_type": "learn", "practice_assignment": f"Set up a local sandbox environment for {s3}."},
        {"day_number": 18, "week_number": 3, "title": f"{s3} Practical Implementation", "description": f"Build real features or analyses powered by {s3}.", "task_type": "practice", "practice_assignment": f"Benchmark performance and document trade-offs."},
        {"day_number": 21, "week_number": 3, "title": f"Start Capstone Portfolio Project", "description": f"Scope a flagship {target_role} capstone integrating {', '.join(focus[:3])}.", "task_type": "project", "practice_assignment": "Create repo structure, architecture diagram, and baseline prototype."},
        {"day_number": 24, "week_number": 4, "title": f"{s4} & Quality Polish", "description": f"Incorporate {s4}, error handling, and clear visual storytelling into your capstone.", "task_type": "practice", "practice_assignment": "Add tests, metrics summary, and screenshots to README."},
        {"day_number": 27, "week_number": 4, "title": "Resume & Case Study Alignment", "description": "Update your resume bullets with accurate, measurable project outcomes.", "task_type": "learn", "practice_assignment": "Run your updated resume through Resume Analyzer and Job Matcher."},
        {"day_number": 30, "week_number": 4, "title": "Mock Interview & Launch Readiness", "description": f"Complete a full {target_role} mock interview defending your capstone decisions.", "task_type": "project", "practice_assignment": "Complete one Technical and one Behavioral session in AI Mock Interview."},
    ]


def analyze_skill_gap_and_roadmap(
    target_role: str,
    existing_skills: List[str],
    experience_level: str = "Fresher / Entry-Level",
    user_settings: Optional[UserAISettings] = None,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    bench = _match_benchmark(target_role)
    existing_clean = list(dict.fromkeys([s.strip() for s in existing_skills if s.strip()]))
    existing_lower = {s.lower() for s in existing_clean}

    missing_tech = [s for s in bench["technical"] if s.lower() not in existing_lower]
    matched_tech = [s for s in existing_clean if s.lower() in {b.lower() for b in bench["technical"]}]
    high_priority = missing_tech[:4] if missing_tech else bench["technical"][:3]

    prompt = SKILL_GAP_USER.format(
        target_role=target_role,
        existing_skills=", ".join(existing_clean) or "None specified",
        missing_skills=", ".join(missing_tech) or "None",
        experience_level=experience_level,
    )

    llm_res = llm_manager.generate(
        system_prompt=SKILL_GAP_SYSTEM,
        user_prompt=prompt,
        user_settings=user_settings,
        db=db,
        expect_json=True,
        temperature=0.3,
    )

    if llm_res and llm_res.parsed_json and isinstance(llm_res.parsed_json.get("daily_tasks"), list):
        d = llm_res.parsed_json
        tasks = []
        for idx, t in enumerate(d["daily_tasks"][:20]):
            if not isinstance(t, dict) or not t.get("title"):
                continue
            tasks.append(
                {
                    "day_number": int(t.get("day_number") or (idx * 2 + 1)),
                    "week_number": max(1, min(4, int(t.get("week_number") or (idx // 3 + 1)))),
                    "title": str(t["title"])[:240],
                    "description": str(t.get("description") or t["title"]),
                    "task_type": str(t.get("task_type") or "learn") if t.get("task_type") in {"learn", "practice", "project"} else "learn",
                    "practice_assignment": str(t.get("practice_assignment") or ""),
                }
            )
        if tasks:
            return {
                "target_role": target_role,
                "existing_skills": existing_clean,
                "missing_skills": missing_tech,
                "high_priority_skills": list(d.get("high_priority_skills") or high_priority)[:6],
                "recommended_technical_skills": list(d.get("recommended_technical_skills") or missing_tech)[:8],
                "recommended_soft_skills": list(d.get("recommended_soft_skills") or bench["soft"])[:5],
                "weekly_goals": list(d.get("weekly_goals") or [])[:4],
                "project_recommendations": list(d.get("project_recommendations") or bench["projects"])[:4],
                "roadmap_summary": str(d.get("roadmap_summary") or f"30-day roadmap tailored for {target_role}."),
                "daily_tasks": tasks,
                "provider_used": f"{llm_res.provider_used}:{llm_res.model_used}",
                "is_demo_mode": False,
                "coverage_pct": round((len(matched_tech) / max(1, len(bench["technical"]))) * 100.0, 1),
            }

    weekly_goals = [
        f"Week 1: Close primary gap in {high_priority[0] if high_priority else target_role} fundamentals & hands-on drills",
        f"Week 2: Build fluency in {high_priority[1] if len(high_priority) > 1 else 'applied tooling'} with real datasets",
        f"Week 3: Architect capstone project integrating {', '.join(existing_clean[:2] or ['Python'])} + {high_priority[0] if high_priority else 'new skills'}",
        "Week 4: Polish documentation, align resume keywords, and complete mock interviews",
    ]
    tasks = _build_demo_tasks(target_role, missing_tech, existing_clean)
    return {
        "target_role": target_role,
        "existing_skills": existing_clean,
        "missing_skills": missing_tech,
        "high_priority_skills": high_priority,
        "recommended_technical_skills": missing_tech[:6] or bench["technical"][:5],
        "recommended_soft_skills": bench["soft"],
        "weekly_goals": weekly_goals,
        "project_recommendations": bench["projects"],
        "roadmap_summary": (
            f"30-day bridge roadmap for {target_role}: leverages your existing skills "
            f"({', '.join(existing_clean[:4]) or 'foundations'}) while targeting {', '.join(high_priority[:3])}."
        ),
        "daily_tasks": tasks,
        "provider_used": "demo-curriculum-engine",
        "is_demo_mode": True,
        "coverage_pct": round((len(matched_tech) / max(1, len(bench["technical"]))) * 100.0, 1),
    }
