from pathlib import Path

from streamlit.testing.v1 import AppTest


STREAMLIT_APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"


def test_streamlit_wrapper_embeds_configured_website(monkeypatch):
    monkeypatch.setenv("AI_INTERVIEWER_WEB_URL", "https://interviewer.example.com")

    app = AppTest.from_file(str(STREAMLIT_APP)).run()

    assert not app.exception
    assert not app.error
