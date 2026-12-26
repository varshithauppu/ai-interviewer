from __future__ import annotations

import textwrap
from typing import Any

import pymupdf

from app.services.scoring import clamp_score


SKILL_CRITERIA = {
    "Technical knowledge": "technical accuracy",
    "Communication skills": "clarity",
    "Answer relevance": "relevance",
    "Problem-solving skills": "practical reasoning",
    "Confidence and clarity": "clarity",
}


def calculate_skill_scores(question_evaluations: list[dict[str, Any]]) -> dict[str, float]:
    collected: dict[str, list[float]] = {name: [] for name in SKILL_CRITERIA}
    for item in question_evaluations:
        criteria = {
            str(criterion.get("name", "")).strip().casefold(): clamp_score(criterion.get("score"))
            for criterion in item.get("criterion_scores", [])
            if isinstance(criterion, dict)
        }
        for label, criterion_name in SKILL_CRITERIA.items():
            score = criteria.get(criterion_name)
            if score is not None:
                collected[label].append(score)
    return {
        label: round(sum(scores) / len(scores), 1) if scores else 0.0
        for label, scores in collected.items()
    }


def build_question_insights(question_evaluations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    insights = []
    for index, item in enumerate(question_evaluations, start=1):
        criteria = [
            criterion
            for criterion in item.get("criterion_scores", [])
            if isinstance(criterion, dict)
        ]
        missing = [
            f"{criterion.get('name', 'Scoring criterion')} scored {clamp_score(criterion.get('score')):.0f}%."
            for criterion in criteria
            if clamp_score(criterion.get("score")) < 70
        ]
        strengths = item.get("strengths")
        if not isinstance(strengths, list) or not strengths:
            strengths = [
                f"{criterion.get('name', 'Criterion')} scored {clamp_score(criterion.get('score')):.0f}%."
                for criterion in criteria
                if clamp_score(criterion.get("score")) >= 70
            ]
        improvements = item.get("improvements")
        if not isinstance(improvements, list) or not improvements:
            improvements = missing or ["No lower-scoring criterion was identified in this answer."]
        suggested_answer = item.get("suggested_answer")
        if not isinstance(suggested_answer, str) or not suggested_answer.strip():
            suggested_answer = "No rewritten answer was saved for this interview."
        insights.append({
            "number": index,
            "question": str(item.get("question") or "Question unavailable"),
            "answer": str(item.get("answer") or "No answer was saved."),
            "score": clamp_score(item.get("total_score")),
            "strengths": [str(value) for value in strengths if isinstance(value, str) and value.strip()],
            "missing": missing or ["No lower-scoring criterion was identified in this answer."],
            "suggested_answer": suggested_answer.strip(),
            "recommendations": [
                str(value) for value in improvements if isinstance(value, str) and value.strip()
            ],
            "category": str(item.get("category") or "Interview"),
        })
    return insights


def build_local_recommendations(
    skill_scores: dict[str, float],
    question_evaluations: list[dict[str, Any]],
) -> dict[str, list[str]]:
    ranked_skills = sorted(
        skill_scores.items(),
        key=lambda item: item[1],
    )
    improvement_areas = [
        f"{name} (average score: {score:.0f}%)"
        for name, score in ranked_skills[:3]
        if score < 70
    ]
    if not improvement_areas:
        improvement_areas = [
            f"{name} (average score: {score:.0f}%)"
            for name, score in ranked_skills[:3]
        ]

    weak_technical = [
        item for item in question_evaluations
        if next(
            (
                clamp_score(criterion.get("score"))
                for criterion in item.get("criterion_scores", [])
                if isinstance(criterion, dict)
                and str(criterion.get("name", "")).casefold() == "technical accuracy"
            ),
            100.0,
        ) < 70
    ]
    technical_topics = list(dict.fromkeys(
        str(item.get("category") or "Technical fundamentals")
        for item in weak_technical
    )) or ["No specific low-scoring technical topic was identified."]

    clarity_score = skill_scores.get("Communication skills", 0.0)
    communication_tips = (
        ["Use a clear structure, then support each key point with a specific example."]
        if clarity_score < 70
        else ["Keep answers concise and preserve the clear structure reflected in your scores."]
    )
    practice_questions = [
        f"Retry this question with a clearer example: {item.get('question', '')}"
        for item in sorted(
            question_evaluations,
            key=lambda value: clamp_score(value.get("total_score")),
        )[:3]
        if item.get("question")
    ]
    if not practice_questions:
        practice_questions = ["Complete an interview to receive question-specific practice prompts."]
    preparation_plan = [
        f"Review {improvement_areas[0]} using the question feedback."
        if improvement_areas else "Review the saved answer feedback and choose a target skill.",
        "Practise one suggested question and include a concrete example.",
        "Complete another interview and compare the saved skill scores.",
    ]
    return {
        "top_areas_to_improve": improvement_areas,
        "technical_topics": technical_topics,
        "communication_tips": communication_tips,
        "suggested_practice_questions": practice_questions,
        "preparation_plan": preparation_plan,
    }


def create_performance_report(
    result: dict[str, Any],
    skill_scores: dict[str, float],
    question_insights: list[dict[str, Any]],
    recommendations: dict[str, list[str]],
) -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    y = 54

    def add_line(text: str = "", *, heading: bool = False) -> None:
        nonlocal page, y
        font_size = 15 if heading else 10
        color = (0.16, 0.32, 0.29) if heading else (0.18, 0.2, 0.19)
        safe_text = str(text).encode("latin-1", "replace").decode("latin-1")
        width = 72 if heading else 96
        lines = textwrap.wrap(safe_text, width=width, break_long_words=True) or [""]
        for line in lines:
            if y > 755:
                page = document.new_page()
                y = 54
            page.insert_text(
                pymupdf.Point(54, y),
                line,
                fontname="helv",
                fontsize=font_size,
                color=color,
            )
            y += 23 if heading else 15
        if heading:
            y += 3

    add_line("AI Interviewer | Performance Report", heading=True)
    add_line(f"Candidate: {result.get('candidate_name') or 'Candidate'}")
    add_line(f"Role: {result.get('role') or 'Interview'}")
    add_line(f"Interview date: {result.get('interview_date') or 'Not available'}")
    add_line(f"Overall score: {clamp_score(result.get('overall_score')):.1f} / 100")
    add_line("Skill performance", heading=True)
    for name, score in skill_scores.items():
        add_line(f"{name}: {score:.1f} / 100")

    insights = build_question_insights(result.get("question_evaluations", []))
    add_line("Strengths", heading=True)
    strength_items = list(dict.fromkeys(
        strength for insight in insights for strength in insight["strengths"]
    ))
    for item in strength_items or result.get("strengths", []):
        add_line(f"- {item}")
    add_line("Areas to improve", heading=True)
    weak_items = list(dict.fromkeys(
        recommendation for insight in insights for recommendation in insight["recommendations"]
    ))
    for item in weak_items or result.get("improvement_areas", []):
        add_line(f"- {item}")

    add_line("Question-by-question feedback", heading=True)
    for insight in question_insights:
        add_line(f"Q{insight['number']} ({insight['score']:.0f}/100): {insight['question']}", heading=True)
        add_line(f"Answer: {insight['answer']}")
        add_line(f"Strengths: {'; '.join(insight['strengths']) or 'Not recorded'}")
        add_line(f"Missing: {'; '.join(insight['missing'])}")
        add_line(f"Suggested answer: {insight['suggested_answer']}")
        add_line(f"Recommendations: {'; '.join(insight['recommendations'])}")

    for title, key in (
        ("Top areas to improve", "top_areas_to_improve"),
        ("Technical topics", "technical_topics"),
        ("Communication tips", "communication_tips"),
        ("Suggested practice questions", "suggested_practice_questions"),
        ("Preparation plan", "preparation_plan"),
    ):
        add_line(title, heading=True)
        for item in recommendations.get(key, []):
            add_line(f"- {item}")

    report = document.tobytes()
    document.close()
    return report
