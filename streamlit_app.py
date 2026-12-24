import os
from urllib.parse import urlsplit

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError


def get_website_url() -> str | None:
    configured_url = os.environ.get("AI_INTERVIEWER_WEB_URL")
    if configured_url:
        return configured_url.strip()
    try:
        secret_url = st.secrets.get("AI_INTERVIEWER_WEB_URL")
    except StreamlitSecretNotFoundError:
        return None
    return secret_url.strip() if isinstance(secret_url, str) else None


st.set_page_config(
    page_title="AI Interviewer",
    page_icon=":speech_balloon:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

website_url = get_website_url()
if not website_url:
    st.error("The AI Interviewer website URL is not configured.")
    st.markdown(
        "Add `AI_INTERVIEWER_WEB_URL` to your Streamlit secrets. "
        "Set it to the public root URL of the deployed FastAPI website."
    )
    st.code('AI_INTERVIEWER_WEB_URL = "https://your-ai-interviewer-api.example.com"', language="toml")
    st.stop()

try:
    parsed_url = urlsplit(website_url)
except ValueError:
    st.error("`AI_INTERVIEWER_WEB_URL` is not a valid URL.")
    st.stop()

if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc or parsed_url.username or parsed_url.password:
    st.error("`AI_INTERVIEWER_WEB_URL` must be an absolute HTTP or HTTPS URL without embedded credentials.")
    st.stop()

st.markdown(
    """
    <style>
      .block-container { max-width: 1440px; padding-top: 1rem; padding-bottom: 1rem; }
      iframe { border: 0; border-radius: 14px; }
    </style>
    """,
    unsafe_allow_html=True,
)
st.iframe(website_url.rstrip("/"), height=920)
