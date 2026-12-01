import re
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.ai.llm_provider import llm_manager
from app.ai.prompt_templates import (
    INTERVIEW_EVAL_SYSTEM,
    INTERVIEW_EVAL_USER,
    INTERVIEW_QUESTIONS_SYSTEM,
    INTERVIEW_QUESTIONS_USER,
)
from app.models.user import UserAISettings

QUESTION_BANK: Dict[str, List[str]] = {
    "Technical": [
        "Walk me through the architecture of a technical project you built and explain one major design trade-off you made.",
        "How do you diagnose and fix a performance bottleneck in an API or data processing pipeline?",
        "Explain how you ensure data validation, error handling, and reproducibility in production Python code.",
        "What is the difference between synchronous and asynchronous execution, and when would you choose one over the other?",
        "How do you design automated tests for a feature that depends on an external service or database?",
    ],
    "HR": [
        "Tell me about yourself and why this specific role aligns with your career trajectory.",
        "What motivates you when learning an unfamiliar technology under a tight deadline?",
        "Describe a piece of constructive feedback you received and how you acted on it.",
        "Where do you see yourself growing over the next 12 to 24 months in this role?",
        "Why are you interested in joining a fast-paced engineering or analytics team right now?",
    ],
    "Behavioral": [
        "Tell me about a time you faced an unexpected technical blocker close to a deadline. How did you resolve it?",
        "Describe a situation where you had to explain a complex technical result to a non-technical stakeholder.",
        "Tell me about a disagreement you had with a teammate on an implementation approach and how you reached consensus.",
        "Give an example of a project mistake or bug you caught—what process change did you adopt afterward?",
        "Describe a time you took initiative beyond your assigned responsibilities to improve a workflow.",
    ],
    "SQL": [
        "Explain the difference between WHERE and HAVING, and give an example of when both appear in the same query.",
        "How do ROW_NUMBER(), RANK(), and DENSE_RANK() behave differently on tied values? Give a practical use case.",
        "How would you write a query to calculate 7-day rolling active users or month-over-month retention?",
        "What causes slow SQL queries on large tables, and how do indexes, CTEs, and query plans help diagnose them?",
        "How do you handle NULL values safely in joins, aggregations, and conditional CASE expressions?",
    ],
    "Python": [
        "Compare lists, tuples, sets, and dictionaries in Python in terms of mutability, lookup complexity, and typical use cases.",
        "What are generators and list comprehensions, and when do generators save significant memory?",
        "Explain how Python decorators and context managers work, with a practical backend or data engineering example.",
        "How do you structure a clean Python project with virtual environments, type hints, Pydantic validation, and Pytest?",
        "What is the Global Interpreter Lock (GIL), and how does it affect CPU-bound vs I/O-bound concurrency in Python?",
    ],
    "Data Analytics": [
        "Suppose a product's daily conversion rate dropped 12% yesterday. Walk me through your step-by-step investigation.",
        "How do you define and validate a North Star metric alongside guardrail metrics for a new product feature?",
        "Explain how you handle missing values, duplicate records, and outliers before building an executive dashboard.",
        "Walk through how you design and interpret an A/B test, including sample size, p-value, and practical significance.",
        "How do you design a star schema and DAX/SQL KPI layer so dashboards remain fast and consistent?",
    ],
    "Machine Learning": [
        "Explain the bias-variance trade-off and how you diagnose overfitting vs underfitting on a real dataset.",
        "Why is accuracy misleading on imbalanced classification datasets, and which metrics (PR-AUC, F1, ROC-AUC) do you use instead?",
        "How do you prevent data leakage during feature scaling, imputation, and cross-validation?",
        "Compare tree-based ensembles (Random Forest / XGBoost) with linear models and neural networks on tabular data.",
        "How would you evaluate and monitor a semantic similarity or LLM/RAG pipeline in production?",
    ],
}


def _clamp(val: Any, default: float) -> float:
    try:
        return round(max(0.0, min(100.0, float(val))), 1)
    except (TypeError, ValueError):
        return default


def generate_interview_questions(
    job_role: str,
    experience_level: str,
    interview_type: str,
    difficulty_level: str,
    candidate_context: str = "",
    count: int = 5,
    user_settings: Optional[UserAISettings] = None,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    prompt = INTERVIEW_QUESTIONS_USER.format(
        count=count,
        job_role=job_role,
        experience_level=experience_level,
        interview_type=interview_type,
        difficulty_level=difficulty_level,
        candidate_context=candidate_context[:1500] or "Standard candidate",
    )
    llm_res = llm_manager.generate(
        system_prompt=INTERVIEW_QUESTIONS_SYSTEM,
        user_prompt=prompt,
        user_settings=user_settings,
        db=db,
        expect_json=True,
        temperature=0.4,
    )
    if llm_res and llm_res.parsed_json and isinstance(llm_res.parsed_json.get("questions"), list):
        qs = [str(q).strip() for q in llm_res.parsed_json["questions"] if str(q).strip()][:count]
        if qs:
            return {"questions": qs, "provider_used": f"{llm_res.provider_used}:{llm_res.model_used}"}

    bank = QUESTION_BANK.get(interview_type, QUESTION_BANK["Technical"])
    questions = [
        f"[{difficulty_level} • {job_role}] {q}" if idx == 0 else q
        for idx, q in enumerate(bank[:count])
    ]
    return {"questions": questions, "provider_used": "demo-interview-bank"}


def evaluate_interview_answer(
    job_role: str,
    experience_level: str,
    interview_type: str,
    difficulty_level: str,
    question: str,
    answer: str,
    user_settings: Optional[UserAISettings] = None,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    prompt = INTERVIEW_EVAL_USER.format(
        job_role=job_role,
        experience_level=experience_level,
        interview_type=interview_type,
        difficulty_level=difficulty_level,
        question=question,
        answer=answer[:4000],
    )
    llm_res = llm_manager.generate(
        system_prompt=INTERVIEW_EVAL_SYSTEM,
        user_prompt=prompt,
        user_settings=user_settings,
        db=db,
        expect_json=True,
        temperature=0.25,
    )
    if llm_res and llm_res.parsed_json:
        d = llm_res.parsed_json
        tech = _clamp(d.get("technical_accuracy"), 70.0)
        comm = _clamp(d.get("communication_score"), 72.0)
        rel = _clamp(d.get("relevance_score"), 74.0)
        conf = _clamp(d.get("confidence_score"), 70.0)
        comp = _clamp(d.get("completeness_score"), 68.0)
        overall = _clamp(d.get("overall_question_score"), round((tech + comm + rel + conf + comp) / 5.0, 1))
        return {
            "technical_accuracy": tech,
            "communication_score": comm,
            "relevance_score": rel,
            "confidence_score": conf,
            "completeness_score": comp,
            "overall_question_score": overall,
            "strengths": list(d.get("strengths") or ["Clear attempt at addressing the prompt."])[:5],
            "weaknesses": list(d.get("weaknesses") or ["Add more concrete metrics or edge-case detail."])[:5],
            "improved_answer": str(d.get("improved_answer") or ""),
            "follow_up_question": str(d.get("follow_up_question") or "Can you share a concrete example from your own work?"),
            "provider_used": f"{llm_res.provider_used}:{llm_res.model_used}",
        }

    # Deterministic NLP-based evaluation for Demo Mode
    words = answer.split()
    wc = len(words)
    lower = answer.lower()
    hedges = len(re.findall(r"\b(maybe|probably|guess|kind of|sort of|i think|not sure)\b", lower))
    q_terms = {w.strip("?,.;:()").lower() for w in question.split() if len(w) > 4}
    overlap = sum(1 for t in q_terms if t in lower)
    has_example = bool(re.search(r"\b(example|for instance|project|built|implemented|metric|percent|%|sql|python|model|query)\b", lower))

    completeness = min(94.0, 32.0 + wc * 1.1) if wc < 60 else min(94.0, 80.0 + min(14.0, (wc - 60) * 0.15))
    relevance = min(95.0, 48.0 + overlap * 9.0 + (12.0 if has_example else 0.0))
    technical_acc = min(93.0, 45.0 + (22.0 if has_example else 5.0) + min(24.0, wc * 0.45))
    communication = min(94.0, 52.0 + (20.0 if "." in answer else 5.0) + min(18.0, wc * 0.35))
    confidence = max(40.0, min(92.0, 76.0 - hedges * 6.0 + (10.0 if wc >= 25 else -12.0)))

    overall = round(
        0.30 * technical_acc
        + 0.20 * communication
        + 0.20 * relevance
        + 0.15 * confidence
        + 0.15 * completeness,
        1,
    )

    strengths = []
    if wc >= 35:
        strengths.append("Provided a structured multi-sentence explanation with reasonable depth.")
    if has_example:
        strengths.append("Grounded the explanation with concrete technical terminology or an applied example.")
    if hedges == 0 and wc >= 20:
        strengths.append("Communicated decisively without excessive hedging language.")
    if not strengths:
        strengths.append("Directly responded to the core interview prompt.")

    weaknesses = []
    if wc < 35:
        weaknesses.append("Answer is brief; expand with a concrete example, edge cases, and measurable results.")
    if not has_example:
        weaknesses.append("Include a real project or scenario example to demonstrate hands-on mastery.")
    if hedges > 0:
        weaknesses.append(f"Detected {hedges} hedging phrase(s) (e.g., 'maybe', 'not sure') which can reduce perceived confidence.")

    improved = (
        f"A strong {job_role} response should open with a crisp 1-sentence definition, explain the core trade-off or mechanism, "
        f"and conclude with a concrete example from your own work (e.g., what you implemented, why you chose it, and the measured outcome)."
    )
    follow_up = f"What edge case or failure mode would you watch out for when applying that in a production {job_role} scenario?"

    return {
        "technical_accuracy": round(technical_acc, 1),
        "communication_score": round(communication, 1),
        "relevance_score": round(relevance, 1),
        "confidence_score": round(confidence, 1),
        "completeness_score": round(completeness, 1),
        "overall_question_score": overall,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "improved_answer": improved,
        "follow_up_question": follow_up,
        "provider_used": "demo-nlp-evaluator",
    }


def compile_performance_report(answers: List[Any], job_role: str, interview_type: str) -> Dict[str, Any]:
    if not answers:
        return {
            "overall_score": 0.0,
            "dimension_averages": {},
            "verdict": "Incomplete",
            "top_strengths": [],
            "focus_areas": [],
        }

    n = len(answers)
    dims = {
        "technical_accuracy": round(sum(a.technical_accuracy for a in answers) / n, 1),
        "communication": round(sum(a.communication_score for a in answers) / n, 1),
        "relevance": round(sum(a.relevance_score for a in answers) / n, 1),
        "confidence": round(sum(a.confidence_score for a in answers) / n, 1),
        "completeness": round(sum(a.completeness_score for a in answers) / n, 1),
    }
    overall = round(sum(a.overall_question_score for a in answers) / n, 1)
    verdict = (
        "Strong Hire Readiness" if overall >= 82
        else "Interview Ready with Minor Polish" if overall >= 68
        else "Developing — Practice Recommended"
    )

    all_strengths = []
    all_weaknesses = []
    for a in answers:
        all_strengths.extend(a.strengths or [])
        all_weaknesses.extend(a.weaknesses or [])

    return {
        "overall_score": overall,
        "questions_answered": n,
        "job_role": job_role,
        "interview_type": interview_type,
        "dimension_averages": dims,
        "verdict": verdict,
        "top_strengths": list(dict.fromkeys(all_strengths))[:5],
        "focus_areas": list(dict.fromkeys(all_weaknesses))[:5],
    }
