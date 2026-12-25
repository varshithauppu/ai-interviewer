from app.config import get_settings
from app.services.groq import GroqService


def fallback_resume_analysis(resume_text: str) -> dict:
    words = resume_text.replace("\n", " ").split()
    preview = " ".join(words[:55]).strip()
    return {
        "summary": preview + ("..." if len(words) > 55 else ""),
        "skills": [],
        "education": [],
        "experience": [],
        "projects": [],
        "certifications": [],
        "soft_skills": [],
        "tools": [],
        "potential_areas_to_ask": [],
        "missing_or_unclear_information": ["Live AI analysis is unavailable; configure GROQ_API_KEY."],
    }


def fallback_questions(role: str, count: int) -> list[dict[str, str]]:
    templates = [
        ("Introduction and background", "Please introduce yourself and briefly describe your career goal."),
        ("Resume-based", f"Which experience best prepares you for the {role} role?"),
        ("Technical", f"What technical concept is most important for a {role} to understand?"),
        ("Project and experience", "Describe a project you are proud of and your contribution."),
        ("Problem-solving", "Describe a difficult problem you solved and how you approached it."),
        ("Behavioural", "Tell me about a time you handled feedback or disagreed with a teammate."),
        ("Technical", f"How would you communicate a complex {role} topic to a nontechnical stakeholder?"),
        ("Situational", "How would you prioritise work when several tasks share a close deadline?"),
        ("Resume-based", "What skill from your resume would you most want to develop further?"),
        ("Behavioural", "What would you do if you discovered a mistake after delivering work?"),
    ]
    return [{"question": text, "category": category} for category, text in templates[:count]]


def fallback_evaluation(question: str, answer: str) -> dict:
    length = len(answer.strip())
    relevance = 70 if length >= 40 else 40
    return {
        "relevance_score": relevance,
        "technical_score": 55 if length >= 80 else 35,
        "clarity_score": 65 if length >= 40 else 35,
        "completeness_score": 60 if length >= 100 else 35,
        "reasoning_score": 55 if length >= 80 else 35,
        "strengths": ["You provided a response to the question."],
        "improvement": ["Add a specific example and explain your reasoning clearly."],
        "feedback": (
            "LOCAL PRACTICE ESTIMATE: This is offline practice feedback. "
            "Add a specific example and explain your reasoning clearly."
        ),
    }
