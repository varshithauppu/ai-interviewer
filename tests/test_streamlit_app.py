import os
from pathlib import Path

import pytest
from fastapi import FastAPI, File, HTTPException, UploadFile
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from streamlit.testing.v1 import AppTest

from app.streamlit_api import APIRequestError, apply_backend_secrets, request_api
from app.database import get_db


STREAMLIT_APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"


def test_native_streamlit_app_renders_without_a_backend_url():
    app = AppTest.from_file(str(STREAMLIT_APP)).run(timeout=15)

    assert not app.exception
    assert any(button.label == "Try the demo" for button in app.button)

    next(button for button in app.button if button.label == "Try the demo").click().run(timeout=15)

    assert not app.exception
    assert any(widget.label == "Target job role" for widget in app.text_input)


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
