import pytest
import pymupdf
import httpx
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.main as main
import app.api.routes as routes
from app.database import Base, get_db
from app.main import app
from app.services.resume import extract_pdf_text, validate_pdf_upload
from app.services.analytics import (
    build_local_recommendations,
    build_question_insights,
    calculate_skill_scores,
    create_performance_report,
)
from app.services.scoring import weighted_score
from app.services.video import VideoService
from app.services.groq import GroqService, GroqRateLimitError, QuestionGenerationError


@pytest.fixture
def client(monkeypatch, tmp_path):
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)

    def get_test_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    monkeypatch.setattr(main, "engine", test_engine)
    monkeypatch.setattr(routes, "storage_dir", tmp_path / "resumes")
    monkeypatch.setattr(routes.settings, "interview_question_count", 3)
    app.dependency_overrides[get_db] = get_test_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    test_engine.dispose()


def make_test_pdf():
    document = pymupdf.open()
    page = document.new_page()
    page.insert_textbox(
        pymupdf.Rect(50, 50, 550, 750),
        "Python developer with experience building APIs and data tools. " * 8,
    )
    content = document.tobytes()
    document.close()
    return content


def test_weighted_score_calculation():
    score = weighted_score({
        "relevance": 100,
        "technical": 100,
        "clarity": 100,
        "completeness": 100,
        "reasoning": 100,
    })
    assert score == 100.0


def test_account_registration_login_and_logout(client):
    payload = {
        "name": "Ananya Sharma",
        "email": "ANANYA@example.com",
        "password": "secure-passphrase",
    }
    registered = client.post("/api/auth/register", json=payload)
    assert registered.status_code == 201
    registration = registered.json()
    assert registration["user"]["email"] == "ananya@example.com"
    assert registration["access_token"]

    duplicate = client.post("/api/auth/register", json=payload)
    assert duplicate.status_code == 409

    wrong_password = client.post("/api/auth/login", json={
        "email": "ananya@example.com",
        "password": "wrong-passphrase",
    })
    assert wrong_password.status_code == 401

    logged_in = client.post("/api/auth/login", json={
        "email": "ananya@example.com",
        "password": "secure-passphrase",
    })
    assert logged_in.status_code == 200
    token = logged_in.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/auth/me", headers=headers).json()["name"] == "Ananya Sharma"

    logout = client.post("/api/auth/logout", headers=headers)
    assert logout.status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_authenticated_interviews_are_attached_to_account(client, monkeypatch):
    account = client.post("/api/auth/register", json={
        "name": "Ananya",
        "email": "ananya@example.com",
        "password": "secure-passphrase",
    }).json()
    headers = {"Authorization": f"Bearer {account['access_token']}"}
    candidate = client.post(
        "/api/candidates",
        headers=headers,
        json={"name": "Ananya"},
    )
    assert candidate.status_code == 201
    interview = client.post(
        "/api/interviews",
        headers=headers,
        json={"candidate_id": candidate.json()["id"], "role": "Python Developer"},
    )
    assert interview.status_code == 201
    history = client.get("/api/account/interviews", headers=headers)
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["id"] == interview.json()["id"]
    assert history.json()[0]["owner_token"] == interview.json()["owner_token"]

    demo_candidate = client.post("/api/candidates", json={"name": "Demo Visitor"})
    blocked = client.post(
        "/api/interviews",
        headers=headers,
        json={"candidate_id": demo_candidate.json()["id"], "role": "Data Analyst"},
    )
    assert blocked.status_code == 403
    assert client.get("/api/account/interviews").status_code == 401


def test_pdf_validation_rejects_non_pdf():
    with pytest.raises(ValueError, match="Only PDF"):
        validate_pdf_upload("resume.txt", "text/plain", b"%PDF-test", 5 * 1024 * 1024)


def test_pdf_validation_rejects_empty_pdf():
    with pytest.raises(ValueError, match="empty"):
        validate_pdf_upload("resume.pdf", "application/pdf", b"", 5 * 1024 * 1024)


def test_pdf_validation_rejects_bad_signature():
    with pytest.raises(ValueError, match="signature"):
        validate_pdf_upload("resume.pdf", "application/pdf", b"not-a-pdf", 5 * 1024 * 1024)


def test_unreadable_pdf_error():
    with pytest.raises(ValueError, match="could not be read"):
        extract_pdf_text(b"%PDF-1.4\nbroken")


def test_candidate_interview_workflow(client):
    candidate = client.post("/api/candidates", json={"name": "Ananya"})
    assert candidate.status_code == 201
    candidate_id = candidate.json()["id"]

    interview = client.post("/api/interviews", json={
        "candidate_id": candidate_id,
        "role": "Python Developer",
    })
    assert interview.status_code == 201
    body = interview.json()
    assert body["owner_token"]

    headers = {"X-Session-Token": body["owner_token"]}
    mode = client.post(
        f"/api/interviews/{body['id']}/mode",
        json={"mode": "text"},
        headers=headers,
    )
    assert mode.status_code == 200


def test_interview_can_complete_after_one_answer(client, monkeypatch):
    analysis = {"summary": "Python developer", "skills": ["Python"]}
    monkeypatch.setattr(routes.groq, "analyze_resume", lambda text: analysis)
    monkeypatch.setattr(routes.groq, "generate_questions", lambda role, resume, count: [
        {"question": f"Question {index}", "category": "Technical"}
        for index in range(1, count + 1)
    ])
    monkeypatch.setattr(
        routes.groq,
        "evaluate_answer",
        lambda *args: {
            "relevance_score": 80,
            "technical_score": 70,
            "clarity_score": 90,
            "completeness_score": 60,
            "reasoning_score": 50,
            "feedback": "Good response; add a concrete example.",
        },
    )

    candidate = client.post("/api/candidates", json={"name": "Ananya", "email": "ananya@example.com"}).json()
    assert candidate["email"] == "ananya@example.com"
    interview = client.post("/api/interviews", json={
        "candidate_id": candidate["id"],
        "role": "Python Developer",
    }).json()
    headers = {"X-Session-Token": interview["owner_token"]}

    upload = client.post(
        f"/api/interviews/{interview['id']}/resume",
        headers=headers,
        files={"file": ("resume.pdf", make_test_pdf(), "application/pdf")},
    )
    assert upload.status_code == 200
    client.post(
        f"/api/interviews/{interview['id']}/mode",
        headers=headers,
        json={"mode": "text"},
    )
    client.post(f"/api/interviews/{interview['id']}/start", headers=headers)
    current = client.get(
        f"/api/interviews/{interview['id']}/questions/current",
        headers=headers,
    ).json()
    client.post(
        f"/api/interviews/{interview['id']}/answers",
        headers=headers,
        json={"question_id": current["id"], "answer_text": "I use Python to build and test reliable APIs."},
    )

    complete = client.post(
        f"/api/interviews/{interview['id']}/complete",
        headers=headers,
    )
    assert complete.status_code == 200
    detail = client.get(
        f"/api/interviews/{interview['id']}",
        headers=headers,
    )
    assert detail.status_code == 200
    assert detail.json()["status"] == "completed"


def test_complete_text_interview_workflow_with_mocked_ai(client, monkeypatch):
    analysis = {
        "summary": "Python developer with practical experience building APIs and data tools.",
        "skills": ["Python", "SQL"],
        "education": [],
        "experience": [],
        "projects": [],
        "certifications": [],
        "soft_skills": [],
        "tools": [],
        "potential_areas_to_ask": [],
        "missing_or_unclear_information": [],
    }
    questions = [
        {"question": f"Practice question {index} for Python Developer?", "category": "Technical"}
        for index in range(1, 9)
    ]
    evaluation_calls = 0
    rate_limit_once = True
    evaluation = {
        "relevance_score": 80,
        "technical_score": 70,
        "clarity_score": 90,
        "completeness_score": 60,
        "reasoning_score": 50,
        "strengths": ["Clear, organized explanation."],
        "improvement": ["Add a measurable result."],
        "suggested_answer": "I designed the API, tested edge cases, and measured its reliability.",
        "feedback": "Good response; include a concrete example.",
    }
    recommendation_calls = 0
    monkeypatch.setattr(routes.groq, "analyze_resume", lambda text: analysis)
    monkeypatch.setattr(routes.groq, "generate_questions", lambda role, resume, count: questions[:count])
    monkeypatch.setattr(routes.settings, "groq_api_key", "test-key")

    def evaluate_with_one_rate_limit(*args):
        nonlocal evaluation_calls, rate_limit_once
        evaluation_calls += 1
        if rate_limit_once and evaluation_calls == 2:
            rate_limit_once = False
            raise GroqRateLimitError("The AI service is rate limited.")
        return evaluation

    monkeypatch.setattr(routes.groq, "evaluate_answer", evaluate_with_one_rate_limit)

    def make_recommendations(role, evaluations):
        nonlocal recommendation_calls
        recommendation_calls += 1
        assert role == "Python Developer"
        assert evaluations
        return {
            "top_areas_to_improve": ["Practical reasoning"],
            "technical_topics": ["API testing"],
            "communication_tips": ["Use a concise example."],
            "suggested_practice_questions": ["How do you test an API?"],
            "preparation_plan": ["Practise one API example."],
        }

    monkeypatch.setattr(routes.groq, "generate_performance_recommendations", make_recommendations)

    candidate = client.post("/api/candidates", json={"name": "Ananya"}).json()
    interview = client.post("/api/interviews", json={
        "candidate_id": candidate["id"],
        "role": "Python Developer",
    }).json()
    headers = {"X-Session-Token": interview["owner_token"]}

    upload = client.post(
        f"/api/interviews/{interview['id']}/resume",
        headers=headers,
        files={"file": ("resume.pdf", make_test_pdf(), "application/pdf")},
    )
    assert upload.status_code == 200
    assert upload.json()["analysis"]["summary"] == analysis["summary"]

    assert client.post(
        f"/api/interviews/{interview['id']}/mode",
        headers=headers,
        json={"mode": "text"},
    ).status_code == 200
    start = client.post(f"/api/interviews/{interview['id']}/start", headers=headers)
    assert start.status_code == 200
    assert start.json()["question_count"] == 3
    assert start.json()["question_source"] == "ai"

    for index in range(3):
        current = client.get(
            f"/api/interviews/{interview['id']}/questions/current",
            headers=headers,
        ).json()
        assert current["sequence_number"] == index + 1
        answer = client.post(
            f"/api/interviews/{interview['id']}/answers",
            headers=headers,
            json={
                "question_id": current["id"],
                "answer_text": "I would solve this by designing a clear API and testing it with practical examples.",
            },
        )
        assert answer.status_code == 200

    complete = client.post(f"/api/interviews/{interview['id']}/complete", headers=headers)
    assert complete.status_code == 200
    assert evaluation_calls == 2
    result = client.get(f"/api/interviews/{interview['id']}/result", headers=headers)
    assert result.status_code == 200
    assert len(result.json()["question_evaluations"]) == 3
    assert result.json()["score_notice"]
    assert "local practice estimates" in result.json()["score_notice"]
    assert result.json()["question_evaluations"][0]["feedback"] == evaluation["feedback"]
    assert result.json()["question_evaluations"][0]["strengths"] == evaluation["strengths"]
    assert result.json()["question_evaluations"][0]["improvements"] == evaluation["improvement"]
    assert result.json()["question_evaluations"][0]["suggested_answer"] == evaluation["suggested_answer"]
    assert all(
        item["feedback"].startswith("LOCAL PRACTICE ESTIMATE:")
        for item in result.json()["question_evaluations"][1:]
    )
    headers = {"X-Session-Token": interview["owner_token"]}
    first_recommendations = client.post(
        f"/api/interviews/{interview['id']}/recommendations",
        headers=headers,
    )
    second_recommendations = client.post(
        f"/api/interviews/{interview['id']}/recommendations",
        headers=headers,
    )
    assert first_recommendations.status_code == 200
    assert second_recommendations.json() == first_recommendations.json()
    assert first_recommendations.json()["source"] == "ai"
    assert recommendation_calls == 1


def test_analytics_uses_only_saved_scores_and_creates_a_pdf_report():
    evaluations = [{
        "question": "How would you test an API?",
        "answer": "I would verify responses and test edge cases.",
        "category": "Technical",
        "total_score": 72,
        "criterion_scores": [
            {"name": "Relevance", "score": 80},
            {"name": "Technical accuracy", "score": 60},
            {"name": "Clarity", "score": 85},
            {"name": "Completeness", "score": 70},
            {"name": "Practical reasoning", "score": 65},
        ],
        "strengths": ["Clear explanation."],
        "improvements": ["Add edge-case examples."],
        "suggested_answer": "I test expected results, errors, and boundary cases.",
    }]
    scores = calculate_skill_scores(evaluations)
    assert scores["Technical knowledge"] == 60
    assert scores["Communication skills"] == 85
    assert scores["Answer relevance"] == 80
    assert scores["Problem-solving skills"] == 65
    assert scores["Confidence and clarity"] == 85

    insights = build_question_insights(evaluations)
    assert insights[0]["missing"] == [
        "Technical accuracy scored 60%.",
        "Practical reasoning scored 65%.",
    ]
    recommendations = build_local_recommendations(scores, evaluations)
    assert recommendations["technical_topics"] == ["Technical"]
    assert "Technical knowledge" in recommendations["top_areas_to_improve"][0]

    report = create_performance_report(
        {
            "candidate_name": "Test Candidate",
            "role": "Python Developer",
            "interview_date": "2026-12-26",
            "overall_score": 72,
            "question_evaluations": evaluations,
        },
        scores,
        insights,
        recommendations,
    )
    document = pymupdf.open(stream=report, filetype="pdf")
    extracted_text = "\n".join(page.get_text() for page in document)
    document.close()
    assert "Test Candidate" in extracted_text
    assert "Suggested answer" in extracted_text


@pytest.mark.parametrize(
    ("generation_error", "notice"),
    [
        (QuestionGenerationError, "complete question set"),
        (GroqRateLimitError, "rate limited"),
    ],
)
def test_text_interview_uses_visible_fallback_when_ai_questions_unavailable(
    client, monkeypatch, generation_error, notice
):
    analysis = {"summary": "Synthetic Python developer profile.", "skills": ["Python"]}
    monkeypatch.setattr(routes.groq, "analyze_resume", lambda text: analysis)

    def incomplete_questions(*args):
        raise generation_error("synthetic question-generation failure")

    monkeypatch.setattr(routes.groq, "generate_questions", incomplete_questions)

    candidate = client.post("/api/candidates", json={"name": "Test Candidate"}).json()
    interview = client.post("/api/interviews", json={
        "candidate_id": candidate["id"],
        "role": "Python Developer",
    }).json()
    headers = {"X-Session-Token": interview["owner_token"]}

    upload = client.post(
        f"/api/interviews/{interview['id']}/resume",
        headers=headers,
        files={"file": ("resume.pdf", make_test_pdf(), "application/pdf")},
    )
    assert upload.status_code == 200
    assert client.post(
        f"/api/interviews/{interview['id']}/mode",
        headers=headers,
        json={"mode": "text"},
    ).status_code == 200

    start = client.post(f"/api/interviews/{interview['id']}/start", headers=headers)

    assert start.status_code == 200
    assert start.json()["question_source"] == "fallback"
    assert start.json()["question_count"] == 3
    assert notice in start.json()["question_notice"]


def test_video_service_returns_managed_agent_embed_url(monkeypatch):
    service = VideoService()
    monkeypatch.setattr(service.settings, "beyond_presence_agent_id", "agent-id-123")

    result = service.create_session("interview-id")

    assert result == {
        "available": True,
        "embed_url": "https://bey.chat/agent-id-123",
    }


def test_video_service_requires_a_valid_agent_id(monkeypatch):
    service = VideoService()
    monkeypatch.setattr(service.settings, "beyond_presence_agent_id", "https://evil.example")

    result = service.create_session("interview-id")

    assert result["available"] is False
    assert "BEYOND_PRESENCE_AGENT_ID" in result["message"]


def test_groq_model_not_found_has_configuration_guidance(monkeypatch):
    service = GroqService()
    monkeypatch.setattr(service.settings, "groq_api_key", "test-key")
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    response = httpx.Response(
        404,
        json={"error": {"code": "model_not_found"}},
        request=request,
    )

    def reject_model(*args, **kwargs):
        response.raise_for_status()

    monkeypatch.setattr("app.services.groq.httpx.post", reject_model)
    with pytest.raises(RuntimeError, match="GROQ_MODEL"):
        service._request_json("system", "user")


def test_question_generation_retries_and_normalizes_response(monkeypatch):
    service = GroqService()
    responses = iter([
        {"questions": [{"question": "Only one question", "category": "Technical"}]},
        {"questions": [
            {"question_text": "How would you test an API?", "category": "Technical"},
            {"text": "How do you prioritize tasks?"},
        ]},
    ])
    monkeypatch.setattr(service, "_request_json", lambda system, user: next(responses))

    result = service.generate_questions("Python Developer", {}, 2)

    assert result == [
        {"question": "How would you test an API?", "category": "Technical"},
        {"question": "How do you prioritize tasks?", "category": "General"},
    ]


def test_question_generation_raises_clear_error_after_retry(monkeypatch):
    service = GroqService()
    monkeypatch.setattr(service, "_request_json", lambda system, user: {"questions": []})

    with pytest.raises(QuestionGenerationError, match="complete interview question set"):
        service.generate_questions("Python Developer", {}, 2)
