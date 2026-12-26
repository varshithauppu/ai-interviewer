import os
from pathlib import Path

import pytest
from fastapi import FastAPI, File, HTTPException, UploadFile
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from streamlit.testing.v1 import AppTest

from app.streamlit_api import APIRequestError, apply_backend_secrets, request_api
from app.database import Base, get_db
from app.models import (
    AnswerEvaluation,
    AnswerEvaluationDetails,
    Candidate,
    InterviewAnswer,
    InterviewQuestion,
    InterviewRecommendations,
    InterviewSession,
)


STREAMLIT_APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"


def test_native_streamlit_app_renders_without_a_backend_url():
    app = AppTest.from_file(str(STREAMLIT_APP)).run(timeout=15)

    assert not app.exception
    assert any(button.label == "Try the demo" for button in app.button)

    next(button for button in app.button if button.label == "Try the demo").click().run(timeout=15)

    assert not app.exception
    assert any(widget.label == "Target job role" for widget in app.text_input)


def test_analytics_dashboard_renders_from_saved_interview_data(monkeypatch):
    import app.main as main

    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(test_engine)
    test_session_local = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)
    with test_session_local() as db:
        candidate = Candidate(name="Analytics Candidate")
        interview = InterviewSession(
            candidate=candidate,
            role="Python Developer",
            owner_token="analytics-owner-token",
            interview_mode="text",
            status="completed",
            overall_score=78,
        )
        question = InterviewQuestion(
            session=interview,
            question_text="How do you test an API?",
            category="Technical",
            sequence_number=1,
        )
        answer = InterviewAnswer(
            question=question,
            answer_text="I test normal responses, invalid inputs, and edge cases.",
        )
        evaluation = AnswerEvaluation(
            answer=answer,
            relevance_score=80,
            technical_score=75,
            clarity_score=85,
            completeness_score=70,
            reasoning_score=65,
            total_score=76.5,
            feedback="A clear answer with a useful testing example.",
        )
        evaluation.details = AnswerEvaluationDetails(
            strengths=["Clear, organized answer."],
            improvements=["Mention automated regression tests."],
            suggested_answer="I test normal, error, boundary, and regression cases.",
        )
        db.add(interview)
        db.flush()
        db.add(InterviewRecommendations(
            interview_id=interview.id,
            recommendations={
                "top_areas_to_improve": ["Practical reasoning"],
                "technical_topics": ["API testing"],
                "communication_tips": ["Keep the example concise."],
                "suggested_practice_questions": ["How would you test an API?"],
                "preparation_plan": ["Practise API test cases."],
            },
            source="ai",
        ))
        interview_id = interview.id
        db.commit()

    test_session_local = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)

    def get_test_db():
        db = test_session_local()
        try:
            yield db
        finally:
            db.close()

    monkeypatch.setattr(main, "engine", test_engine)
    main.app.dependency_overrides[get_db] = get_test_db
    app = AppTest.from_file(str(STREAMLIT_APP))
    app.session_state["page"] = "analytics"
    app.session_state["demo_mode"] = True
    app.session_state["demo_history"] = [{
        "id": interview_id,
        "owner_token": "analytics-owner-token",
        "candidate_name": "Analytics Candidate",
        "role": "Python Developer",
        "status": "completed",
        "mode": "text",
        "overall_score": 78,
        "completed_at": "2026-12-26T12:00:00+00:00",
        "question_count": 1,
    }]
    try:
        app.run(timeout=30)
        assert not app.exception
        assert any("Your interview performance" in item.value for item in app.title)
        assert len(app.get("plotly_chart")) == 3
        assert any(
            button.label == "Download performance report"
            for button in app.sidebar.download_button
        )
    finally:
        main.app.dependency_overrides.clear()
        test_engine.dispose()


def test_streamlit_toml_settings_are_applied_to_backend_environment(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("MAX_RESUME_SIZE_MB", raising=False)

    apply_backend_secrets({
        "GROQ_API_KEY": "test-key",
        "MAX_RESUME_SIZE_MB": 8,
        "UNRELATED_SETTING": "ignored",
    })

    assert os.environ["GROQ_API_KEY"] == "test-key"
    assert os.environ["MAX_RESUME_SIZE_MB"] == "8"
    assert "UNRELATED_SETTING" not in os.environ


def test_streamlit_secret_settings_reject_toml_tables_and_arrays():
    with pytest.raises(ValueError, match="TOML string or number"):
        apply_backend_secrets({"GROQ_API_KEY": ["not", "a", "scalar"]})


def test_native_streamlit_api_calls_fastapi_in_process():
    api_app = FastAPI()

    @api_app.get("/health")
    def health():
        return {"ok": True}

    @api_app.get("/failure")
    def failure():
        raise HTTPException(status_code=409, detail="Expected failure")

    @api_app.post("/upload")
    def upload(file: UploadFile = File(...)):
        return {"filename": file.filename, "content": file.file.read().decode("utf-8")}

    assert request_api(api_app, "GET", "/health") == {"ok": True}
    with pytest.raises(APIRequestError, match="Expected failure"):
        request_api(api_app, "GET", "/failure")
    assert request_api(
        api_app,
        "POST",
        "/upload",
        files={"file": ("resume.pdf", b"pdf content", "application/pdf")},
    ) == {"filename": "resume.pdf", "content": "pdf content"}


def test_native_adapter_uses_existing_account_api_without_public_backend(monkeypatch):
    import app.main as main

    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    test_session_local = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)

    def get_test_db():
        db = test_session_local()
        try:
            yield db
        finally:
            db.close()

    monkeypatch.setattr(main, "engine", test_engine)
    main.app.dependency_overrides[get_db] = get_test_db
    try:
        registered = request_api(
            main.app,
            "POST",
            "/api/auth/register",
            json_body={
                "name": "Streamlit Candidate",
                "email": "streamlit@example.com",
                "password": "secure-passphrase",
            },
        )
        assert registered["user"]["email"] == "streamlit@example.com"
        with pytest.raises(APIRequestError, match="Email or password is incorrect"):
            request_api(
                main.app,
                "POST",
                "/api/auth/login",
                json_body={"email": "streamlit@example.com", "password": "incorrect"},
            )
    finally:
        main.app.dependency_overrides.clear()
        test_engine.dispose()
