from __future__ import annotations

from typing import Any

import plotly.graph_objects as go
import streamlit as st
from fastapi import FastAPI
from streamlit.errors import StreamlitSecretNotFoundError

from app.services.analytics import (
    build_local_recommendations,
    build_question_insights,
    calculate_skill_scores,
    create_performance_report,
)
from app.services.scoring import clamp_score
from app.streamlit_api import APIRequestError, apply_backend_secrets, request_api


st.set_page_config(
    page_title="AI Interviewer",
    page_icon=":speech_balloon:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

try:
    apply_backend_secrets(st.secrets)
except StreamlitSecretNotFoundError:
    pass
except ValueError as exc:
    st.error(str(exc))
    st.stop()


@st.cache_resource
def get_fastapi_app() -> FastAPI:
    from app.main import app

    return app


def backend_request(
    method: str,
    path: str,
    *,
    json_body: Any = None,
    files: dict[str, tuple[str, bytes, str]] | None = None,
    anonymous: bool = False,
    include_owner: bool = True,
    owner_token: str | None = None,
) -> Any:
    headers: dict[str, str] = {}
    account = st.session_state.get("account")
    if account and not anonymous and not st.session_state.get("demo_mode"):
        headers["Authorization"] = f"Bearer {account['access_token']}"
    interview = st.session_state.get("active_interview")
    if interview and include_owner:
        headers["X-Session-Token"] = interview["owner_token"]
    elif owner_token:
        headers["X-Session-Token"] = owner_token
    return request_api(
        get_fastapi_app(),
        method,
        path,
        headers=headers,
        json_body=json_body,
        files=files,
    )


for key, default in {
    "page": "home",
    "account": None,
    "demo_mode": False,
    "active_interview": None,
    "resume_analysis": None,
    "question_notice": "",
    "mode_notice": "",
    "result": None,
    "demo_history": [],
    "analytics_result_cache": {},
    "analytics_recommendation_cache": {},
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


st.markdown(
    """
    <style>
      :root {
        --blue: #6558d3;
        --blue-dark: #4d40b5;
        --ink: #28263b;
        --muted: #77758b;
        --line: #e9e6f1;
        --lavender: #f0edff;
        --mint: #e4f7f0;
        --peach: #fff0e6;
      }
      [data-testid="stAppViewContainer"] {
        color: var(--ink);
        background: radial-gradient(ellipse at 12% 0%, #f5f1ff 0, transparent 30rem), #fffefd;
      }
      [data-testid="stHeader"] { background: rgba(255, 254, 253, .9); }
      [data-testid="stToolbar"], #MainMenu, footer { visibility: hidden; height: 0; }
      .block-container { max-width: 1180px; padding: .8rem 1.4rem 3rem; }
      .analytics-hero { border: 1px solid #e5e1f5; border-radius: 22px; padding: 1.5rem 1.8rem; background: linear-gradient(120deg,#f6f3ff,#f3f8ff 72%,#f4fbf7); }
      .analytics-card { min-height: 135px; border: 1px solid #e7e5f0; border-radius: 16px; padding: 14px 16px; background: #fff; box-shadow: 0 8px 22px rgba(65,55,115,.06); }
      .analytics-card-label { color: #706b87; font-size: 12px; font-weight: 700; }
      .analytics-card-value { margin-top: 10px; color: #28263b; font-size: 28px; font-weight: 850; }
      .analytics-card-note { margin-top: 5px; color: #7a8190; font-size: 11px; }
      .analytics-subhead { margin: .5rem 0 0; color: #4d40b5; font-weight: 750; }
      .site-header {
        min-height: 68px; display: flex; align-items: center; justify-content: space-between;
        gap: 1.5rem; border-bottom: 1px solid var(--line); margin-bottom: 1rem;
      }
      .brand { display: inline-flex; align-items: center; gap: 10px; font-size: 17px; font-weight: 750; color: var(--ink); }
      .brand, .brand strong { color: var(--ink) !important; }
      .brand strong { color: var(--blue) !important; }
      .brand-mark {
        width: 40px; height: 40px; display: grid; place-items: center; border-radius: 13px;
        color: white; background: linear-gradient(135deg, #8a77e8, #5749c5 72%, #5142b3);
        box-shadow: 0 8px 20px rgba(101, 88, 211, .24);
      }
      .main-nav { display: flex; justify-content: center; gap: 1.5rem; }
      .main-nav a, a.eyebrow { color: #59647a !important; font-size: 13px; font-weight: 700; text-decoration: none; }
      .main-nav a:hover, a.eyebrow:hover { color: var(--blue) !important; }
      .eyebrow { color: var(--blue); font-size: .72rem; font-weight: 800; letter-spacing: .13em; text-transform: uppercase; }
      .hero {
        min-height: 480px; display: grid; grid-template-columns: 1fr 1fr; align-items: center;
        gap: 3rem; padding: 2rem 0 3.5rem;
      }
      .hero-badge {
        display: inline-flex; align-items: center; gap: 9px; border: 1px solid #dfd9fb;
        border-radius: 999px; padding: 7px 11px; color: #625e79; background: #f8f6ff;
        font-size: 12px; font-weight: 800;
      }
      .hero-badge i { width: 8px; height: 8px; border-radius: 50%; background: #45b69a; }
      .hero h1 { margin: 18px 0; font-size: clamp(42px, 5vw, 65px); line-height: 1.04; letter-spacing: -.05em; }
      .hero h1 span { background: linear-gradient(95deg, #6558d3 12%, #8b68d8 55%, #4bb49d 100%); background-clip: text; color: transparent; }
      .hero-copy { max-width: 540px; color: var(--muted); font-size: 16px; line-height: 1.75; }
      .trust-row { display: flex; flex-wrap: wrap; gap: 1rem; margin-top: 1.5rem; color: #657187; font-size: 11px; font-weight: 700; }
      .trust-row span::first-letter { color: #45b69a; }
      .hero-visual { position: relative; display: grid; place-items: center; min-height: 390px; }
      .preview-glow { position: absolute; width: 390px; height: 390px; border-radius: 50%; background: radial-gradient(circle, rgba(137,118,232,.2), rgba(118,190,169,.09) 48%, transparent 70%); }
      .preview-card {
        position: relative; z-index: 2; width: min(100%, 400px); border: 1px solid #dde5f4; border-radius: 18px;
        background: white; box-shadow: 0 28px 70px rgba(41,70,125,.16); padding: 14px; transform: rotate(.5deg);
      }
      .preview-top { display: flex; align-items: center; justify-content: space-between; padding: 7px; font-size: 12px; font-weight: 800; }
      .timer-chip { border-radius: 999px; padding: 6px 10px; color: #4c5a70; background: #f2f5fa; font-size: 11px; }
      .video-preview { min-height: 210px; display: grid; place-items: center; border-radius: 12px; background: linear-gradient(145deg,#f0edff,#e3f5ef 68%,#fff0e6); }
      .avatar-face {
        width: 105px; height: 105px; display: grid; place-items: center; border: 8px solid rgba(255,255,255,.75);
        border-radius: 50%; background: linear-gradient(145deg,#fff,#e8e2ff); color: #5b4fc2;
        font-size: 30px; font-weight: 800; box-shadow: 0 15px 35px rgba(87,73,197,.18);
      }
      .avatar-label { margin-top: 8px; color: #59647a; font-size: 11px; font-weight: 700; }
      .question-preview { margin-top: 11px; border: 1px solid #edf0f6; border-radius: 10px; padding: 11px 14px; }
      .question-preview small { color: var(--blue); font-size: 9px; font-weight: 800; letter-spacing: .08em; }
      .question-preview p { margin: 5px 0 0; font-size: 12px; font-weight: 700; }
      .floating-card {
        position: absolute; z-index: 3; display: flex; align-items: center; gap: 9px; border: 1px solid #edf0f6;
        border-radius: 12px; background: white; padding: 10px 12px; box-shadow: 0 13px 35px rgba(35,62,112,.14);
      }
      .floating-card.score { right: -8px; bottom: 6px; }
      .floating-card.skills { left: -12px; top: 36px; }
      .floating-card small, .floating-card strong { display: block; }
      .floating-card small { color: var(--muted); font-size: 9px; }
      .floating-card strong { margin-top: 2px; font-size: 12px; }
      .floating-icon { width: 34px; height: 34px; display: grid; place-items: center; border-radius: 10px; background: var(--lavender); color: var(--blue); }
      .landing-section { padding: 4rem 0; }
      .section-heading { max-width: 620px; margin: 0 auto 2rem; text-align: center; }
      .section-heading h2, .why-copy h2, .cta-section h2 { margin: .35rem 0 .6rem; font-size: 34px; letter-spacing: -.035em; }
      .section-heading p, .why-copy > p { color: var(--muted); line-height: 1.7; }
      .feature-grid, .steps-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
      .feature-card, .step-card {
        min-height: 170px; border: 1px solid var(--line); border-radius: 17px; padding: 20px;
        background: rgba(255,254,253,.9);
      }
      .feature-icon, .step-icon { width: 44px; height: 44px; display: grid; place-items: center; border-radius: 13px; background: var(--lavender); font-size: 20px; }
      .feature-card:nth-child(2) .feature-icon, .step-card:nth-child(2) .step-icon { background: var(--mint); }
      .feature-card:nth-child(3) .feature-icon, .step-card:nth-child(3) .step-icon { background: var(--peach); }
      .feature-card h3, .step-card h3 { margin: 14px 0 6px; font-size: 15px; }
      .feature-card p, .step-card p { margin: 0; color: var(--muted); font-size: 12px; line-height: 1.65; }
      .steps-panel { border: 1px solid #eeeaf7; border-radius: 24px; padding: 2rem; background: linear-gradient(120deg,#f6f3ff 0%,#f4fbf7 100%); }
      .why-panel { border: 1px solid var(--line); border-radius: 20px; padding: 22px; background: white; box-shadow: 0 20px 50px rgba(66,55,128,.1); }
      .skill-line { display: flex; justify-content: space-between; margin: 14px 0 6px; color: #59647a; font-size: 12px; }
      .skill-track { height: 7px; overflow: hidden; border-radius: 999px; background: #edf1f7; }
      .skill-track i { display: block; height: 100%; border-radius: inherit; background: var(--blue); }
      .cta-section { margin: 2rem 0; border-radius: 22px; padding: 2.4rem; color: white; background: linear-gradient(125deg,#5144b5,#6d5ed1 65%,#7e6cd9); }
      .cta-section h2 { color: white; }
      .cta-section p { color: #eeeaff; }
      .site-footer { display: flex; justify-content: space-between; gap: 1rem; border-top: 1px solid var(--line); padding: 1.5rem 0; color: var(--muted); font-size: 12px; }
      .auth-promo {
        min-height: 420px; border-radius: 24px; padding: 2.5rem; color: white;
        background: linear-gradient(145deg,#4f43b2,#695bd0 65%,#8070dc);
        box-shadow: 0 22px 55px rgba(76,64,170,.2);
      }
      .auth-promo h2 { margin: 1rem 0; font-size: 38px; line-height: 1.12; letter-spacing: -.04em; }
      .auth-promo p { color: #ece9ff; line-height: 1.7; }
      [data-testid="stVerticalBlockBorderWrapper"] { border-color: var(--line); border-radius: 18px; background: white; }
      [data-testid="stForm"] { border: 1px solid var(--line); border-radius: 17px; padding: 1.2rem; background: white; }
      [data-testid="stMetric"] { border: 1px solid var(--line); border-radius: 15px; padding: 1rem; background: white; }
      [data-testid="stExpander"] { border-radius: 14px; background: white; }
      div.stButton > button {
        min-height: 2.7rem; border: 1px solid var(--line) !important; border-radius: 11px;
        background: white !important; color: var(--ink) !important; font-weight: 700;
      }
      div.stButton > button[kind="primary"] {
        border-color: var(--blue) !important; background: var(--blue) !important; color: white !important;
      }
      div.stButton > button[kind="primary"]:hover { border-color: var(--blue-dark) !important; background: var(--blue-dark) !important; }
      div.stButton > button:not([kind="primary"]):hover { border-color: #d8d2f3 !important; color: var(--blue) !important; }
      input, textarea { border-radius: 10px !important; }
      @media (max-width: 760px) {
        .block-container { padding-right: 1rem; padding-left: 1rem; }
        .main-nav { display: none; }
        .hero { grid-template-columns: 1fr; gap: 1rem; padding: 2rem 0; }
        .hero h1 { font-size: 43px; }
        .hero-visual { min-height: 330px; }
        .preview-glow { width: 300px; height: 300px; }
        .floating-card { display: none; }
        .feature-grid, .steps-grid { grid-template-columns: 1fr; }
        .landing-section { padding: 2.5rem 0; }
        .steps-panel, .cta-section { padding: 1.4rem; }
        .site-footer { flex-direction: column; }
        .auth-promo { min-height: 260px; padding: 1.5rem; }
        .auth-promo h2 { font-size: 30px; }
      }
      :root {
        --blue: #28766b;
        --blue-dark: #18594f;
        --ink: #243330;
        --muted: #71807a;
        --line: #e5e9df;
        --lavender: #eaf3e9;
        --mint: #e1f2e8;
        --peach: #fff0e2;
        color-scheme: light;
      }
      [data-testid="stAppViewContainer"] {
        font-family: "DM Sans", "Segoe UI", sans-serif;
        background:
          radial-gradient(ellipse at 4% 4%, rgba(245, 218, 189, .42), transparent 28rem),
          radial-gradient(ellipse at 96% 18%, rgba(198, 229, 210, .42), transparent 32rem),
          #fbfaf5;
      }
      [data-testid="stHeader"] { background: rgba(251, 250, 245, .86); }
      .block-container { max-width: 1220px; padding-top: 1rem; padding-bottom: 4rem; }
      .brand { font-size: 18px; letter-spacing: -.03em; }
      .brand strong { color: var(--blue) !important; }
      .brand-mark {
        border-radius: 14px;
        background: linear-gradient(145deg, #32877a, #17584f);
        box-shadow: 0 9px 22px rgba(27, 103, 91, .22);
      }
      .main-nav a, a.eyebrow { color: #64736e !important; }
      .main-nav a:hover, a.eyebrow:hover { color: var(--blue) !important; }
      .eyebrow { color: var(--blue); letter-spacing: .15em; }
      .hero {
        position: relative;
        isolation: isolate;
        overflow: hidden;
        min-height: 510px;
        border: 1px solid rgba(220, 226, 211, .85);
        border-radius: 30px;
        padding: 2.8rem;
        background:
          radial-gradient(circle at 90% 13%, rgba(246, 204, 136, .27), transparent 18rem),
          linear-gradient(125deg, #f3f5e9, #eef6ed 58%, #f9f0e4);
      }
      .hero::after {
        position: absolute;
        z-index: -1;
        right: -70px;
        bottom: -210px;
        width: 380px;
        height: 380px;
        border: 1px solid rgba(40, 118, 107, .12);
        border-radius: 50%;
        box-shadow: 0 0 0 36px rgba(40, 118, 107, .035), 0 0 0 74px rgba(40, 118, 107, .025);
        content: "";
      }
      .hero-badge { border-color: #d8e7d8; color: #506a60; background: rgba(255, 255, 255, .72); }
      .hero-badge i { background: #48a986; }
      .hero h1 { color: #243330; font-size: clamp(44px, 5vw, 67px); }
      h1, h2, h3 {
        color: #20372f;
        font-weight: 850;
        letter-spacing: -.025em;
      }
      .hero h1 { font-weight: 900; letter-spacing: -.05em; }
      [data-testid="stAppViewContainer"] h1,
      [data-testid="stAppViewContainer"] h2,
      [data-testid="stAppViewContainer"] h3 {
        color: #20372f !important;
        font-weight: 850 !important;
        letter-spacing: -.025em;
      }
      [data-testid="stAppViewContainer"] .hero h1 { font-weight: 900 !important; }
      .auth-promo h2, .cta-section h2 { color: #fff; }
      [data-testid="stAppViewContainer"] .auth-promo h2,
      [data-testid="stAppViewContainer"] .cta-section h2 { color: #fff !important; }
      .eyebrow { color: #21675d; font-size: .78rem; font-weight: 850; }
      .hero h1 span {
        background: linear-gradient(95deg, #26766a 8%, #4b9a76 62%, #dd8c68 100%);
        background-clip: text;
      }
      .hero-copy { color: #64736e; }
      .trust-row { color: #65766f; }
      .trust-row span::first-letter { color: #3d9a78; }
      .hero-visual { min-height: 410px; }
      .preview-glow {
        background: radial-gradient(circle, rgba(66, 151, 123, .19), rgba(230, 181, 126, .12) 48%, transparent 70%);
      }
      .preview-card {
        border-color: #e3e7dc;
        border-radius: 22px;
        box-shadow: 0 28px 65px rgba(41, 73, 62, .15);
      }
      .video-preview { background: linear-gradient(145deg, #e7f2e7, #e8f3ec 62%, #fff0df); }
      .avatar-face {
        background: linear-gradient(145deg, #fff, #e2f0e6);
        color: #28766b;
        box-shadow: 0 15px 35px rgba(40, 118, 107, .16);
      }
      .avatar-label { color: #52665e; }
      .question-preview { border-color: #e8ebe3; border-radius: 13px; }
      .floating-card { border-color: #e8ebe3; box-shadow: 0 13px 35px rgba(48, 77, 66, .13); }
      .floating-icon { background: #e4f0e5; color: var(--blue); }
      .landing-section { padding-top: 4.5rem; padding-bottom: 4.5rem; }
      .section-heading h2, .why-copy h2, .cta-section h2 { color: #263530; }
      .section-heading p, .why-copy > p { color: #71807a; }
      .feature-card, .step-card {
        border-color: #e5e9df;
        border-radius: 20px;
        background: rgba(255, 255, 252, .88);
        box-shadow: 0 8px 22px rgba(48, 68, 56, .035);
        transition: transform .2s ease, box-shadow .2s ease, border-color .2s ease;
      }
      .feature-card:hover, .step-card:hover {
        transform: translateY(-4px);
        border-color: #cbded0;
        box-shadow: 0 17px 34px rgba(48, 83, 66, .1);
      }
      .feature-icon, .step-icon { background: #e3f0e5; color: #28766b; }
      .feature-card:nth-child(3n + 2) .feature-icon, .step-card:nth-child(3n + 2) .step-icon {
        background: #fff0d4;
        color: #a6752d;
      }
      .feature-card:nth-child(3n) .feature-icon, .step-card:nth-child(3n) .step-icon {
        background: #ffebe2;
        color: #bd6d50;
      }
      .steps-panel {
        border-color: #e4e9dc;
        border-radius: 28px;
        background: linear-gradient(125deg, #f0f5e9, #eef6ef 58%, #f8f0e4);
      }
      .why-panel {
        border-color: #e5e9df;
        border-radius: 22px;
        background: #fffefa;
        box-shadow: 0 20px 50px rgba(48, 68, 56, .08);
      }
      .skill-line { color: #64736e; }
      .skill-track { background: #edf0e8; }
      .skill-track i { background: linear-gradient(90deg, #28766b, #62a77a); }
      .cta-section {
        position: relative;
        isolation: isolate;
        overflow: hidden;
        border-radius: 26px;
        background: linear-gradient(120deg, #174f47, #26766b 68%, #47886e);
        box-shadow: 0 20px 45px rgba(31, 95, 79, .2);
      }
      .cta-section::after {
        position: absolute;
        z-index: -1;
        right: -25px;
        top: -150px;
        width: 340px;
        height: 340px;
        border: 1px solid rgba(255, 255, 255, .18);
        border-radius: 50%;
        box-shadow: 0 0 0 32px rgba(255, 255, 255, .04), 0 0 0 67px rgba(255, 255, 255, .03);
        content: "";
      }
      .cta-section h2 { color: white; }
      .cta-section p { color: #e4f1e8; }
      .cta-section .eyebrow { color: #e1edb8; }
      .auth-promo {
        border-radius: 26px;
        background: radial-gradient(circle at 90% 10%, rgba(222, 237, 151, .2), transparent 15rem),
          linear-gradient(145deg, #174f47, #26766b 68%, #4a8a70);
        box-shadow: 0 22px 55px rgba(31, 95, 79, .19);
      }
      .auth-promo p { color: #e5f0e8; }
      [data-testid="stVerticalBlockBorderWrapper"], [data-testid="stForm"], [data-testid="stMetric"] {
        border-color: var(--line);
        border-radius: 18px;
        background: rgba(255, 255, 252, .92);
        box-shadow: 0 8px 24px rgba(48, 68, 56, .045);
      }
      [data-testid="stForm"] { padding: 1.35rem; }
      [data-testid="stMetric"] { padding: 1rem 1.15rem; }
      [data-testid="stExpander"] { border-color: var(--line); border-radius: 15px; background: #fffefa; }
      [data-testid="stFileUploaderDropzone"] {
        border: 1px dashed #9abca0 !important;
        border-radius: 18px !important;
        background: linear-gradient(135deg, #f1f6eb, #edf6ee) !important;
        color: #40594d !important;
      }
      [data-testid="stFileUploaderDropzone"]:hover {
        border-color: #4c9980 !important;
        background: #eaf3e9 !important;
      }
      [data-testid="stFileUploaderDropzone"] [data-testid="stBaseButton-secondary"] {
        border: 1px solid #cbdccf !important;
        border-radius: 11px !important;
        background: #fffefa !important;
        color: #21675d !important;
        font-weight: 750 !important;
      }
      [data-testid="stFileUploaderDropzoneInstructions"],
      [data-testid="stFileUploaderDropzoneInstructions"] span {
        color: #567064 !important;
        font-weight: 600;
      }
      [data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] p,
      [data-testid="stRadio"] label, [data-testid="stRadio"] label p,
      [data-testid="stCheckbox"] label, [data-testid="stCheckbox"] label p,
      [data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p {
        color: #40594d !important;
        font-weight: 750 !important;
      }
      [data-testid="stRadio"] input[type="radio"],
      [data-testid="stCheckbox"] input[type="checkbox"] { accent-color: #28766b; }
      [data-testid="stCaptionContainer"],
      [data-testid="stCaptionContainer"] p {
        color: #687d71 !important;
        font-weight: 600 !important;
      }
      div.stButton > button {
        min-height: 2.85rem;
        border-color: #dfe5db !important;
        border-radius: 13px;
        background: #fffefa !important;
        color: #31413b !important;
        font-weight: 750;
        transition: transform .18s ease, box-shadow .18s ease, border-color .18s ease;
      }
      div.stButton > button[kind="primary"] {
        border-color: var(--blue) !important;
        background: linear-gradient(135deg, #328579, #21675d) !important;
        color: white !important;
        box-shadow: 0 8px 18px rgba(34, 112, 98, .17);
      }
      div.stButton > button[kind="primary"]:hover {
        border-color: var(--blue-dark) !important;
        background: var(--blue-dark) !important;
        transform: translateY(-1px);
        box-shadow: 0 11px 22px rgba(34, 112, 98, .22);
      }
      div.stButton > button:not([kind="primary"]):hover {
        border-color: #bdd6c8 !important;
        color: var(--blue) !important;
        transform: translateY(-1px);
      }
      input, textarea { border-radius: 12px !important; }
      [data-testid="stTextInput"] [data-baseweb="input"] > div,
      [data-testid="stNumberInput"] [data-baseweb="input"] > div,
      [data-testid="stDateInput"] [data-baseweb="input"] > div,
      [data-testid="stTextArea"] [data-baseweb="textarea"] > div {
        border-color: #dce4d9 !important;
        background-color: #fffefa !important;
      }
      [data-testid="stTextInputRootElement"],
      [data-testid="stNumberInputRootElement"],
      [data-testid="stDateInputRootElement"],
      [data-testid="stTimeInputRootElement"],
      [data-testid="stTextAreaRootElement"] {
        border: 1px solid #cbdccf !important;
        border-radius: 13px !important;
        background-color: #fffefa !important;
        box-shadow: 0 3px 10px rgba(39, 80, 58, .045);
      }
      [data-testid="stTextInputRootElement"]:focus-within,
      [data-testid="stNumberInputRootElement"]:focus-within,
      [data-testid="stDateInputRootElement"]:focus-within,
      [data-testid="stTimeInputRootElement"]:focus-within,
      [data-testid="stTextAreaRootElement"]:focus-within {
        border-color: #4c9980 !important;
        box-shadow: 0 0 0 3px rgba(76, 153, 128, .14);
      }
      [data-testid="stTextInput"] input,
      [data-testid="stNumberInput"] input,
      [data-testid="stDateInput"] input,
      [data-testid="stTextArea"] textarea {
        color: #243330 !important;
        background-color: #fffefa !important;
        caret-color: #28766b;
        color-scheme: light;
      }
      [data-testid="stWidgetLabel"],
      [data-testid="stWidgetLabel"] p {
        color: #40594d !important;
        font-weight: 750 !important;
      }
      input::placeholder, textarea::placeholder { color: #84948a !important; opacity: 1 !important; }
      input:-webkit-autofill, input:-webkit-autofill:hover, input:-webkit-autofill:focus {
        -webkit-text-fill-color: #243330;
        box-shadow: 0 0 0 1000px #fffefa inset;
      }
      [data-baseweb="input"] > div:focus-within, [data-baseweb="textarea"] > div:focus-within {
        border-color: #4c9980;
        box-shadow: 0 0 0 3px rgba(76, 153, 128, .13);
      }
      [data-testid="stProgress"] > div > div { background: linear-gradient(90deg, #28766b, #68a77d); }
      @media (max-width: 760px) {
        .block-container { padding-top: .5rem; }
        .hero { min-height: 0; padding: 1.5rem; border-radius: 23px; }
        .hero-visual { min-height: 330px; }
        .landing-section { padding-top: 2.8rem; padding-bottom: 2.8rem; }
      }
    </style>
    """,
    unsafe_allow_html=True,
)


def set_page(page: str) -> None:
    st.session_state.page = page


def render_topbar() -> None:
    brand, first_action, second_action = st.columns([5, 1, 1])
    with brand:
        st.markdown(
            '<div class="brand"><span class="brand-mark">✦</span><span>AI <strong>Interviewer</strong></span></div>',
            unsafe_allow_html=True,
        )
    with first_action:
        destination = "dashboard" if st.session_state.account or st.session_state.demo_mode else "home"
        label = "Dashboard" if destination == "dashboard" else "Home"
        if st.button(label, key="topbar-home"):
            set_page(destination)
            st.rerun()
    with second_action:
        if st.session_state.account:
            if st.button("Log out", key="topbar-logout"):
                try:
                    backend_request("POST", "/api/auth/logout", include_owner=False)
                except APIRequestError as exc:
                    st.error(str(exc))
                else:
                    st.session_state.account = None
                    st.session_state.active_interview = None
                    st.session_state.demo_mode = False
                    set_page("home")
                    st.rerun()
        elif st.session_state.demo_mode:
            st.caption("Demo mode")


def render_home() -> None:
    header_brand, header_nav, login, signup = st.columns([1.5, 2.6, .8, 1.1])
    with header_brand:
        st.markdown(
            '<div class="brand"><span class="brand-mark">✦</span><span>AI <strong>Interviewer</strong></span></div>',
            unsafe_allow_html=True,
        )
    with header_nav:
        st.markdown(
            '<nav class="main-nav"><a href="#home">Home</a><a href="#features">Features</a>'
            '<a href="#how-it-works">How It Works</a><a href="#about">About</a></nav>',
            unsafe_allow_html=True,
        )
    with login:
        if st.button("Log in", key="home-login"):
            set_page("login")
            st.rerun()
    with signup:
        if st.button("Create account", type="primary", key="home-signup"):
            set_page("signup")
            st.rerun()

    st.markdown(
        """
        <section class="hero" id="home">
          <div>
            <span class="hero-badge"><i></i>Your personal AI interview coach</span>
            <h1>Practice Smarter.<br><span>Interview Better.</span><br>Get Hired.</h1>
            <p class="hero-copy">Your personal AI interviewer helps you prepare for real-world interviews, improve your answers, identify skill gaps, and build confidence.</p>
            <div class="trust-row"><span>✓ Role-specific questions</span><span>✓ Detailed feedback</span><span>✓ Resume analysis</span></div>
          </div>
          <div class="hero-visual" aria-label="AI interview dashboard preview">
            <div class="preview-glow"></div>
            <div class="preview-card">
              <div class="preview-top"><strong>● AI Interview</strong><span class="timer-chip">05:00</span></div>
              <div class="video-preview"><div><div class="avatar-face">AI</div><div class="avatar-label">AI Interviewer</div></div></div>
              <div class="question-preview"><small>QUESTION 3 OF 5</small><p>Describe a challenging project and how you approached it.</p></div>
            </div>
            <div class="floating-card score"><span class="floating-icon">▥</span><div><small>Interview score</small><strong>84/100</strong></div></div>
            <div class="floating-card skills"><span class="floating-icon">◎</span><div><small>Skills detected</small><strong>12 skills</strong></div></div>
          </div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    start, demo, spacer = st.columns([1.25, 1.1, 3.5])
    with start:
        if st.button("Start Free Interview  →", type="primary", use_container_width=True, key="home-start"):
            set_page("setup" if st.session_state.account or st.session_state.demo_mode else "login")
            st.rerun()
    with demo:
        if st.button("Try the demo", use_container_width=True, key="home-demo"):
            st.session_state.account = None
            st.session_state.demo_mode = True
            set_page("setup")
            st.rerun()
    with spacer:
        st.markdown('<a class="eyebrow" href="#features">Explore features ↓</a>', unsafe_allow_html=True)

    features = (
        ("✦", "AI-Powered Interviews", "Practise with questions generated around your resume, projects, and target role."),
        ("▤", "Resume Analysis", "Extract your skills, experience, education, projects, tools, and improvement areas."),
        ("◉", "Video Interview", "Talk with your configured Beyond Presence Managed Agent during interview practice."),
        ("☏", "Text Interview", "Answer questions in a focused experience and move at your own pace."),
        ("▥", "Instant Feedback", "Receive structured answer evaluation and actionable suggestions."),
        ("◎", "Skill Gap Detection", "Identify what to learn next for your target role."),
    )
    feature_cards = "".join(
        f'<article class="feature-card"><span class="feature-icon">{icon}</span><h3>{title}</h3><p>{detail}</p></article>'
        for icon, title, detail in features
    )
    st.markdown(
        f"""
        <section class="landing-section" id="features">
          <div class="section-heading"><span class="eyebrow">Everything you need</span><h2>Prepare with confidence</h2>
          <p>A complete interview practice experience, built around your resume and target role.</p></div>
          <div class="feature-grid">{feature_cards}</div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    steps = (
        ("01", "Enter Your Details", "Add your name and the job role you want to prepare for."),
        ("02", "Upload Your Resume", "Upload a PDF resume so the questions match your experience."),
        ("03", "Start Your Interview", "Choose text or video mode and practise at your own pace."),
        ("04", "Get Your Results", "Review your scorecard, feedback, and recommended improvements."),
    )
    step_cards = "".join(
        f'<article class="step-card"><span class="step-icon">{number}</span><h3>{title}</h3><p>{detail}</p></article>'
        for number, title, detail in steps
    )
    st.markdown(
        f"""
        <section class="landing-section steps-panel" id="how-it-works">
          <div class="section-heading"><span class="eyebrow">How it works</span><h2>Four steps to interview readiness</h2></div>
          <div class="steps-grid">{step_cards}</div>
        </section>
        <section class="landing-section" id="about">
          <div class="section-heading"><span class="eyebrow">Why AI Interviewer</span>
          <h2>Practice the way real interviews work.</h2>
          <p>Build the confidence to communicate clearly, explain your thinking, and support every answer with real experience.</p></div>
        </section>
        <section class="why-panel">
          <strong>Performance overview</strong><span style="float:right;color:#77758b">Practice report</span>
          <div class="skill-line"><span>Communication</span><strong>86%</strong></div><div class="skill-track"><i style="width:86%"></i></div>
          <div class="skill-line"><span>Technical accuracy</span><strong>78%</strong></div><div class="skill-track"><i style="width:78%"></i></div>
          <div class="skill-line"><span>Problem solving</span><strong>82%</strong></div><div class="skill-track"><i style="width:82%"></i></div>
        </section>
        <section class="cta-section"><span class="eyebrow">Start practicing today</span>
          <h2>Ready to Ace Your Next Interview?</h2><p>Take the next step toward your dream career.</p>
        </section>
        <footer class="site-footer"><span>✦ AI Interviewer</span><span>Personalized interview practice for students and job seekers.</span><span>© 2026 AI Interviewer</span></footer>
        """,
        unsafe_allow_html=True,
    )


def render_auth(page: str) -> None:
    render_topbar()
    is_signup = page == "signup"
    promo, form_column = st.columns([1.05, .95], gap="large")
    with promo:
        st.markdown(
            f"""
            <section class="auth-promo">
              <span class="eyebrow" style="color:#d5ceff">{"Get started for free" if is_signup else "Welcome back"}</span>
              <h2>Make every interview a little less intimidating.</h2>
              <p>Get personalized practice, thoughtful feedback, and a clearer path to your next role.</p>
              <p>✓ Questions tailored to your resume<br>✓ Actionable feedback<br>✓ Practice on your schedule</p>
              <strong>Practice. Learn. Improve.</strong>
            </section>
            """,
            unsafe_allow_html=True,
        )
    with form_column:
        st.markdown(
            f'<div class="eyebrow">{"Create your account" if is_signup else "Continue your preparation"}</div>',
            unsafe_allow_html=True,
        )
        st.subheader("Get started" if is_signup else "Welcome back")
        with st.form(f"{page}-form"):
            name = st.text_input("Full name") if is_signup else ""
            email = st.text_input("Email address")
            password = st.text_input("Password", type="password")
            confirmation = st.text_input("Confirm password", type="password") if is_signup else ""
            submitted = st.form_submit_button("Create account" if is_signup else "Log in", type="primary")

        if submitted:
            if is_signup and (not name.strip() or password != confirmation or len(password) < 8):
                st.error("Enter your name, use a password of at least 8 characters, and confirm it correctly.")
                return
            try:
                account = backend_request(
                    "POST",
                    "/api/auth/register" if is_signup else "/api/auth/login",
                    json_body=(
                        {"name": name, "email": email, "password": password}
                        if is_signup
                        else {"email": email, "password": password}
                    ),
                    anonymous=True,
                    include_owner=False,
                )
            except APIRequestError as exc:
                st.error(str(exc))
            else:
                st.session_state.account = account
                st.session_state.demo_mode = False
                set_page("dashboard")
                st.rerun()

        other_page = "login" if is_signup else "signup"
        other_label = "Already have an account? Log in" if is_signup else "New here? Create an account"
        if st.button(other_label, key=f"switch-{other_page}"):
            set_page(other_page)
            st.rerun()
        if st.button("Try the demo without an account", key=f"demo-{page}"):
            st.session_state.account = None
            st.session_state.demo_mode = True
            set_page("setup")
            st.rerun()


def render_dashboard() -> None:
    render_topbar()
    account = st.session_state.account
    if not account and not st.session_state.demo_mode:
        set_page("home")
        st.rerun()
    user = account["user"] if account else {"name": "Guest"}
    st.markdown('<div class="eyebrow">Interview dashboard</div>', unsafe_allow_html=True)
    st.title(f"Welcome, {user['name']}")
    st.write("Prepare, practise, and track your interview progress.")
    if st.button("＋ New interview", type="primary", key="new-interview"):
        st.session_state.active_interview = None
        st.session_state.resume_analysis = None
        set_page("setup")
        st.rerun()

    try:
        history = (
            backend_request("GET", "/api/account/interviews", include_owner=False)
            if account
            else st.session_state.demo_history
        )
    except APIRequestError as exc:
        st.error(str(exc))
        return

    completed = [item for item in history if item.get("status") == "completed"]
    latest = completed[0] if completed else {}
    if st.button(
        "View performance analytics",
        key="dashboard-analytics",
        disabled=not completed,
    ):
        set_page("analytics")
        st.rerun()
    metrics = st.columns(3)
    metrics[0].metric("Interviews", len(history))
    metrics[1].metric("Latest score", f"{round(latest['overall_score'])}/100" if latest.get("overall_score") is not None else "—")
    metrics[2].metric("Practice mode", "Account" if account else "Demo")
    st.subheader("Recent interviews")
    if not history:
        st.info("No interviews yet. Start a new interview to begin practising.")
        return
    for item in history[:10]:
        with st.container(border=True):
            details, score, action = st.columns([4, 1, 1])
            with details:
                st.markdown(f"**{item.get('role') or 'Interview'}**")
                st.caption(f"{item.get('mode') or 'Text'} mode · {item.get('status', 'created').replace('_', ' ').title()}")
            with score:
                st.metric("Score", f"{round(item['overall_score'])}%" if item.get("overall_score") is not None else "—")
            with action:
                if st.button("Open", key=f"open-{item['id']}"):
                    open_history_item(item)


def open_history_item(item: dict[str, Any]) -> None:
    st.session_state.active_interview = {
        "id": item["id"],
        "owner_token": item["owner_token"],
        "candidate_name": item.get("candidate_name", ""),
        "role": item.get("role", ""),
        "status": item.get("status", "created"),
        "mode": item.get("mode"),
    }
    st.session_state.resume_analysis = item.get("resume_analysis")
    if item.get("status") == "completed":
        try:
            st.session_state.result = backend_request(
                "GET",
                f"/api/interviews/{item['id']}/result",
            )
        except APIRequestError as exc:
            st.error(str(exc))
            return
        set_page("result")
    elif item.get("status") == "in_progress":
        set_page("interview")
    elif st.session_state.resume_analysis:
        set_page("analysis")
    else:
        set_page("resume")
    st.rerun()


def render_setup() -> None:
    render_topbar()
    if not st.session_state.account and not st.session_state.demo_mode:
        set_page("home")
        st.rerun()
    st.markdown('<div class="eyebrow">Step 1 of 3 · Your details</div>', unsafe_allow_html=True)
    st.title("Tell us about your next interview")
    account = st.session_state.account
    with st.form("candidate-details"):
        name = st.text_input("Full name", value=account["user"]["name"] if account else "")
        email = st.text_input("Email address", value=account["user"]["email"] if account else "")
        role = st.text_input("Target job role", placeholder="For example, Python Developer")
        submitted = st.form_submit_button("Continue to resume", type="primary")
    if not submitted:
        return
    if not name.strip() or not role.strip():
        st.error("Enter your name and target job role.")
        return
    try:
        candidate = backend_request(
            "POST",
            "/api/candidates",
            json_body={"name": name.strip(), "email": email.strip() or None},
        )
        interview = backend_request(
            "POST",
            "/api/interviews",
            json_body={"candidate_id": candidate["id"], "role": role.strip()},
        )
    except APIRequestError as exc:
        st.error(str(exc))
        return
    st.session_state.active_interview = {
        "id": interview["id"],
        "owner_token": interview["owner_token"],
        "candidate_name": candidate["name"],
        "role": role.strip(),
        "status": "created",
        "mode": "text",
    }
    st.session_state.resume_analysis = None
    st.session_state.result = None
    if st.session_state.demo_mode:
        st.session_state.demo_history = [
            st.session_state.active_interview,
            *st.session_state.demo_history,
        ][:20]
    set_page("resume")
    st.rerun()


def render_resume() -> None:
    render_topbar()
    if not st.session_state.active_interview:
        st.info("Start an interview first.")
        if st.button("Enter interview details"):
            set_page("setup")
            st.rerun()
        return
    st.markdown('<div class="eyebrow">Step 2 of 3 · Resume analysis</div>', unsafe_allow_html=True)
    st.title("Upload your resume")
    st.caption("Upload a text-based PDF. The maximum size is configured by the app.")
    uploaded = st.file_uploader("Resume PDF", type=["pdf"], key=f"resume-{st.session_state.active_interview['id']}")
    if st.button("Analyze resume", type="primary", disabled=uploaded is None):
        if uploaded is None:
            return
        active = st.session_state.active_interview
        try:
            response = backend_request(
                "POST",
                f"/api/interviews/{active['id']}/resume",
                files={"file": (uploaded.name, uploaded.getvalue(), uploaded.type or "application/pdf")},
            )
        except APIRequestError as exc:
            st.error(str(exc))
        else:
            st.session_state.resume_analysis = response["analysis"]
            active["status"] = response["status"]
            update_demo_history(active)
            set_page("analysis")
            st.rerun()


def update_demo_history(active: dict[str, Any]) -> None:
    if not st.session_state.demo_mode:
        return
    st.session_state.demo_history = [
        active if item["id"] == active["id"] else item
        for item in st.session_state.demo_history
    ]


def render_analysis() -> None:
    render_topbar()
    analysis = st.session_state.resume_analysis
    if not analysis:
        st.info("Upload a resume to view its analysis.")
        if st.button("Upload resume"):
            set_page("resume")
            st.rerun()
        return
    st.markdown('<div class="eyebrow">Resume review</div>', unsafe_allow_html=True)
    st.title("Resume analysis complete")
    st.subheader("Professional summary")
    st.write(analysis.get("summary") or "No summary could be extracted.")
    for heading, key in (
        ("Skills", "skills"),
        ("Tools and technologies", "tools"),
        ("Potential topics to ask", "potential_areas_to_ask"),
        ("Education", "education"),
        ("Experience", "experience"),
        ("Projects", "projects"),
        ("Certifications", "certifications"),
        ("Soft skills", "soft_skills"),
        ("Missing or unclear information", "missing_or_unclear_information"),
    ):
        values = analysis.get(key) or []
        if values:
            st.markdown(f"**{heading}**")
            st.write(", ".join(
                value if isinstance(value, str) else str(value)
                for value in values
            ))
    back, next_step = st.columns(2)
    with back:
        if st.button("Upload another resume"):
            set_page("resume")
            st.rerun()
    with next_step:
        if st.button("Choose interview mode", type="primary"):
            set_page("mode")
            st.rerun()


def render_mode() -> None:
    render_topbar()
    st.markdown('<div class="eyebrow">Step 3 of 3 · Interview mode</div>', unsafe_allow_html=True)
    st.title("How would you like to interview?")
    st.caption("Practice sessions are designed for about five minutes.")
    mode = st.radio(
        "Choose a format",
        ("text", "video"),
        format_func=lambda value: "Text interview" if value == "text" else "Video interview",
        horizontal=True,
    )
    st.caption("Video mode requires a Beyond Presence Managed Agent ID in BEYOND_PRESENCE_AGENT_ID.")
    if st.session_state.mode_notice:
        st.warning(st.session_state.mode_notice)
    if st.button("Start interview", type="primary"):
        active = st.session_state.active_interview
        try:
            backend_request("POST", f"/api/interviews/{active['id']}/mode", json_body={"mode": mode})
            start = backend_request("POST", f"/api/interviews/{active['id']}/start")
            st.session_state.question_notice = start.get("question_notice", "")
            st.session_state.mode_notice = ""
            if mode == "video":
                video = backend_request("POST", f"/api/interviews/{active['id']}/video-session")
                if not video.get("available"):
                    st.session_state.mode_notice = f"{video.get('message', 'Video mode is unavailable.')} Continuing in text mode."
                    active["mode"] = "text"
                else:
                    active["mode"] = "video"
                    active["video_url"] = video["embed_url"]
            else:
                active["mode"] = "text"
                active.pop("video_url", None)
        except APIRequestError as exc:
            st.error(str(exc))
            return
        active["status"] = "in_progress"
        update_demo_history(active)
        set_page("interview")
        st.rerun()


def finish_interview() -> None:
    active = st.session_state.active_interview
    try:
        backend_request("POST", f"/api/interviews/{active['id']}/complete")
        st.session_state.result = backend_request(
            "GET",
            f"/api/interviews/{active['id']}/result",
        )
    except APIRequestError as exc:
        st.error(str(exc))
        return
    active["status"] = "completed"
    active["overall_score"] = st.session_state.result["overall_score"]
    active["completed_at"] = str(st.session_state.result.get("interview_date") or "")
    active["question_count"] = len(st.session_state.result.get("question_evaluations", []))
    active["skill_scores"] = calculate_skill_scores(
        st.session_state.result.get("question_evaluations", [])
    )
    update_demo_history(active)
    set_page("result")
    st.rerun()


def render_interview() -> None:
    render_topbar()
    active = st.session_state.active_interview
    if not active:
        st.info("No active interview was found.")
        if st.button("Start an interview"):
            set_page("setup")
            st.rerun()
        return
    try:
        question = backend_request(
            "GET",
            f"/api/interviews/{active['id']}/questions/current",
        )
    except APIRequestError as exc:
        st.error(str(exc))
        return
    if question.get("complete"):
        finish_interview()
        return

    st.markdown('<div class="eyebrow">Interview in progress · 5-minute practice format</div>', unsafe_allow_html=True)
    if st.session_state.mode_notice:
        st.warning(st.session_state.mode_notice)
    if active.get("mode") == "video" and active.get("video_url"):
        st.info("Talk with the video interviewer, then type your answer below to include it in your existing scorecard.")
        st.components.v1.iframe(active["video_url"], height=560, scrolling=True)
    st.title(f"Question {question['sequence_number']} of {question['total']}")
    st.progress((question["sequence_number"] - 1) / question["total"])
    st.caption(question["category"])
    st.subheader(question["text"])
    if question["sequence_number"] == 1 and st.session_state.question_notice:
        st.info(st.session_state.question_notice)
    with st.form(f"answer-{question['id']}"):
        answer = st.text_area("Your answer", max_chars=5000, height=180)
        submitted = st.form_submit_button("Submit answer", type="primary")
    if submitted:
        if not answer.strip():
            st.error("Please enter an answer before continuing.")
        else:
            try:
                backend_request(
                    "POST",
                    f"/api/interviews/{active['id']}/answers",
                    json_body={"question_id": question["id"], "answer_text": answer},
                )
                next_question = backend_request(
                    "GET",
                    f"/api/interviews/{active['id']}/questions/current",
                )
            except APIRequestError as exc:
                st.error(str(exc))
            else:
                if next_question.get("complete"):
                    finish_interview()
                else:
                    st.rerun()
    if st.button("End interview and view results", key="end-interview"):
        finish_interview()


def render_analytics() -> None:
    render_topbar()
    account = st.session_state.account
    if not account and not st.session_state.demo_mode:
        st.info("Log in or choose the demo to view interview analytics.")
        if st.button("Return home", key="analytics-home"):
            set_page("home")
            st.rerun()
        return

    try:
        history = (
            backend_request("GET", "/api/account/interviews", include_owner=False)
            if account
            else st.session_state.demo_history
        )
    except APIRequestError as exc:
        st.error(str(exc))
        return

    completed = [
        item for item in history
        if item.get("status") == "completed" and item.get("overall_score") is not None
    ]
    st.markdown('<div class="eyebrow">Performance analytics</div>', unsafe_allow_html=True)
    st.title("Your interview performance")
    st.write("Evidence-based insights from your saved interview answers and evaluations.")
    if not completed:
        st.info("Complete an interview to unlock your performance dashboard.")
        if st.button("Back to dashboard", key="analytics-empty-back"):
            set_page("dashboard")
            st.rerun()
        return

    def session_label(item: dict[str, Any]) -> str:
        date = item.get("completed_at") or item.get("created_at") or "Date unavailable"
        date_text = str(date).replace("T", " ")[:16]
        score = item.get("overall_score")
        return f"{item.get('role') or 'Interview'} · {date_text} · {round(score)}/100"

    sessions_by_id = {item["id"]: item for item in completed}
    session_ids = list(sessions_by_id)
    selected_id = st.sidebar.selectbox(
        "Interview session",
        session_ids,
        format_func=lambda interview_id: session_label(sessions_by_id[interview_id]),
        key="analytics-session",
    )
    selected = sessions_by_id[selected_id]
    section = st.sidebar.radio(
        "Dashboard sections",
        ("Overview", "Question analysis", "Strengths and growth", "Progress history", "AI recommendations"),
        key="analytics-section",
    )
    if st.sidebar.button("Back to interview dashboard", key="analytics-back"):
        set_page("dashboard")
        st.rerun()

    try:
        result_cache = st.session_state.analytics_result_cache
        if selected_id not in result_cache:
            result_cache[selected_id] = backend_request(
                "GET",
                f"/api/interviews/{selected_id}/result",
                include_owner=False,
                owner_token=selected.get("owner_token"),
            )
        result = result_cache[selected_id]
    except APIRequestError as exc:
        st.error(str(exc))
        return

    question_evaluations = result.get("question_evaluations") or []
    if not question_evaluations:
        st.warning("This completed interview has no saved answer evaluations to chart.")
        return
    skill_scores = calculate_skill_scores(question_evaluations)
    question_insights = build_question_insights(question_evaluations)

    try:
        recommendation_cache = st.session_state.analytics_recommendation_cache
        if selected_id not in recommendation_cache:
            recommendation_cache[selected_id] = backend_request(
                "POST",
                f"/api/interviews/{selected_id}/recommendations",
                include_owner=False,
                owner_token=selected.get("owner_token"),
            )
        recommendation_result = recommendation_cache[selected_id]
    except APIRequestError as exc:
        st.error(f"Could not load saved performance recommendations: {exc}")
        return

    recommendations = recommendation_result["recommendations"]
    if recommendation_result.get("notice"):
        st.warning(recommendation_result["notice"])
    if result.get("score_notice"):
        st.info(result["score_notice"])

    report_pdf = create_performance_report(
        result,
        skill_scores,
        question_insights,
        recommendations,
    )
    st.sidebar.download_button(
        "Download performance report",
        data=report_pdf,
        file_name=f"performance-report-{selected_id[:8]}.pdf",
        mime="application/pdf",
        key=f"analytics-report-{selected_id}",
        use_container_width=True,
    )

    if section == "Overview":
        st.markdown(
            f'<section class="analytics-hero"><span class="eyebrow">Selected interview</span>'
            f'<h2>{selected.get("role") or "Interview"}</h2>'
            f'<p>{session_label(selected)} · {len(question_evaluations)} evaluated questions</p></section>',
            unsafe_allow_html=True,
        )
        metric_definitions = (
            ("🏆", "Overall interview score", clamp_score(result.get("overall_score")), "Weighted answer scores"),
            ("🧠", "Technical knowledge", skill_scores["Technical knowledge"], "Technical accuracy rubric"),
            ("💬", "Communication skills", skill_scores["Communication skills"], "Clarity rubric"),
            ("🎯", "Answer relevance", skill_scores["Answer relevance"], "Relevance rubric"),
            ("🧩", "Problem-solving skills", skill_scores["Problem-solving skills"], "Practical reasoning rubric"),
            ("✨", "Confidence and clarity", skill_scores["Confidence and clarity"], "Clarity score only; confidence is not inferred"),
        )
        for start in range(0, len(metric_definitions), 3):
            columns = st.columns(3)
            for column, (icon, label, score, note) in zip(
                columns, metric_definitions[start:start + 3]
            ):
                with column:
                    st.markdown(
                        f'<div class="analytics-card"><div class="analytics-card-label">{icon} {label}</div>'
                        f'<div class="analytics-card-value">{score:.0f}<span style="font-size:15px"> / 100</span></div>'
                        f'<div class="analytics-card-note">{note}</div></div>',
                        unsafe_allow_html=True,
                    )

        chart_columns = st.columns(2)
        with chart_columns[0]:
            st.subheader("Skill profile")
            radar_labels = [
                "Technical knowledge",
                "Communication",
                "Answer relevance",
                "Problem-solving",
                "Completeness",
            ]
            radar_scores = [
                skill_scores["Technical knowledge"],
                skill_scores["Communication skills"],
                skill_scores["Answer relevance"],
                skill_scores["Problem-solving skills"],
                round(sum(
                    clamp_score(criterion.get("score"))
                    for item in question_evaluations
                    for criterion in item.get("criterion_scores", [])
                    if isinstance(criterion, dict)
                    and str(criterion.get("name", "")).casefold() == "completeness"
                ) / max(1, sum(
                    1 for item in question_evaluations
                    for criterion in item.get("criterion_scores", [])
                    if isinstance(criterion, dict)
                    and str(criterion.get("name", "")).casefold() == "completeness"
                )), 1),
            ]
            fig = go.Figure(go.Scatterpolar(
                r=radar_scores + radar_scores[:1],
                theta=radar_labels + radar_labels[:1],
                fill="toself",
                line={"color": "#6558d3", "width": 2},
                fillcolor="rgba(101,88,211,.18)",
                name="Skill scores",
            ))
            fig.update_layout(
                polar={"radialaxis": {"visible": True, "range": [0, 100], "gridcolor": "#e9e6f1"},
                       "angularaxis": {"gridcolor": "#e9e6f1"}},
                showlegend=False,
                margin={"l": 35, "r": 35, "t": 30, "b": 25},
                height=360,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig, use_container_width=True)
        with chart_columns[1]:
            st.subheader("Question scores")
            bar = go.Figure(go.Bar(
                x=[f"Q{item['number']}" for item in question_insights],
                y=[item["score"] for item in question_insights],
                text=[f"{item['score']:.0f}" for item in question_insights],
                textposition="outside",
                marker_color=["#6558d3" if item["score"] >= 70 else "#79a9d8" for item in question_insights],
                hovertext=[item["question"] for item in question_insights],
                hovertemplate="%{hovertext}<br>Score: %{y:.1f}/100<extra></extra>",
            ))
            bar.update_layout(
                yaxis={"range": [0, 110], "title": "Score out of 100"},
                xaxis_title="Interview question",
                height=360,
                margin={"l": 25, "r": 20, "t": 25, "b": 35},
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                showlegend=False,
            )
            st.plotly_chart(bar, use_container_width=True)

        criterion_scores = [
            clamp_score(criterion.get("score"))
            for item in question_evaluations
            for criterion in item.get("criterion_scores", [])
            if isinstance(criterion, dict) and criterion.get("score") is not None
        ]
        strong_count = sum(score >= 70 for score in criterion_scores)
        improvement_count = len(criterion_scores) - strong_count
        if criterion_scores:
            st.subheader("Strengths versus improvement areas")
            donut = go.Figure(go.Pie(
                labels=["Strengths (70+)", "Areas to improve (<70)"],
                values=[strong_count, improvement_count],
                hole=0.68,
                marker={"colors": ["#6558d3", "#a8c7e5"]},
                textinfo="label+percent",
            ))
            donut.update_layout(
                height=320,
                margin={"l": 20, "r": 20, "t": 25, "b": 20},
                paper_bgcolor="rgba(0,0,0,0)",
                showlegend=False,
                annotations=[{
                    "text": f"{strong_count + improvement_count}<br>criteria",
                    "showarrow": False,
                    "font": {"size": 16, "color": "#28263b"},
                }],
            )
            st.plotly_chart(donut, use_container_width=True)
    elif section == "Question analysis":
        st.subheader("Question-by-question analysis")
        for insight in question_insights:
            with st.expander(
                f"Question {insight['number']} · {insight['score']:.0f}/100 · {insight['category']}"
            ):
                st.markdown("**Interview question**")
                st.write(insight["question"])
                st.markdown("**Your submitted answer**")
                st.write(insight["answer"])
                st.metric("AI evaluation score", f"{insight['score']:.1f}/100")
                st.markdown("**What was good**")
                for item in insight["strengths"]:
                    st.write(f"• {item}")
                st.markdown("**What was missing**")
                for item in insight["missing"]:
                    st.write(f"• {item}")
                st.markdown("**Suggested improved answer**")
                st.write(insight["suggested_answer"])
                st.markdown("**Specific improvement recommendations**")
                for item in insight["recommendations"]:
                    st.write(f"• {item}")
                st.caption(f"Evaluator feedback: {question_evaluations[insight['number'] - 1].get('feedback') or 'Not recorded'}")
    elif section == "Strengths and growth":
        left, right = st.columns(2)
        with left:
            st.subheader("My strengths")
            strong_skills = [
                (name, score) for name, score in skill_scores.items()
                if score >= 70
            ]
            if not strong_skills:
                st.info("No skill area reached the 70-point practice threshold in this interview.")
            for name, score in strong_skills:
                st.write(f"**{name} · {score:.0f}/100**")
            strong_answers = [item for item in question_insights if item["score"] >= 70]
            for item in strong_answers:
                st.write(f"• Question {item['number']}: {item['question']}")
                for strength in item["strengths"]:
                    st.caption(strength)
        with right:
            st.subheader("Areas to improve")
            weak_skills = [
                (name, score) for name, score in skill_scores.items()
                if score < 70
            ]
            if not weak_skills:
                st.success("All measured skill averages reached the 70-point practice threshold.")
            for name, score in weak_skills:
                st.write(f"**{name} · {score:.0f}/100**")
            for item in question_insights:
                if item["score"] < 70 or any(
                    "scored" in text for text in item["missing"]
                ):
                    st.write(f"**Question {item['number']} · {item['category']}**")
                    for improvement in item["recommendations"]:
                        st.caption(f"• {improvement}")
        st.subheader("Practical exercises")
        for item in recommendations["suggested_practice_questions"]:
            st.write(f"• {item}")
    elif section == "Progress history":
        st.subheader("Performance across interview sessions")
        dated_sessions = [
            item for item in reversed(completed)
            if item.get("overall_score") is not None
        ]
        if dated_sessions:
            line = go.Figure(go.Scatter(
                x=[
                    str(item.get("completed_at") or item.get("created_at") or "Date unavailable")
                    for item in dated_sessions
                ],
                y=[clamp_score(item.get("overall_score")) for item in dated_sessions],
                mode="lines+markers",
                line={"color": "#6558d3", "width": 3},
                marker={"size": 9, "color": "#8b78dd"},
                text=[item.get("role") or "Interview" for item in dated_sessions],
                hovertemplate="%{text}<br>%{y:.1f}/100<extra></extra>",
            ))
            line.update_layout(
                yaxis={"range": [0, 100], "title": "Overall score"},
                xaxis_title="Interview date",
                height=380,
                margin={"l": 25, "r": 20, "t": 25, "b": 85},
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis={"tickangle": -25},
                showlegend=False,
            )
            st.plotly_chart(line, use_container_width=True)
            st.dataframe(
                [
                    {
                        "Date": str(item.get("completed_at") or item.get("created_at") or "Unavailable")[:19],
                        "Role": item.get("role") or "Interview",
                        "Questions": item.get("question_count", "Open to view"),
                        "Score": f"{clamp_score(item.get('overall_score')):.1f}/100",
                    }
                    for item in reversed(dated_sessions)
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("Interview dates are not available for the saved sessions.")
    else:
        source_label = "Personalized AI recommendations" if recommendation_result.get("source") == "ai" else "Score-based practice suggestions"
        st.subheader(source_label)
        for title, key in (
            ("Top 3 areas to improve", "top_areas_to_improve"),
            ("Recommended technical topics", "technical_topics"),
            ("Communication improvement tips", "communication_tips"),
            ("Suggested practice questions", "suggested_practice_questions"),
            ("Personalized preparation plan", "preparation_plan"),
        ):
            with st.container(border=True):
                st.markdown(f"**{title}**")
                for item in recommendations.get(key, []):
                    st.write(f"• {item}")


def render_result() -> None:
    render_topbar()
    result = st.session_state.result
    if not result:
        st.info("No scorecard is available yet.")
        if st.button("Return to dashboard"):
            set_page("dashboard")
            st.rerun()
        return
    st.markdown('<div class="eyebrow">Interview scorecard</div>', unsafe_allow_html=True)
    st.title(f"{result['candidate_name']}, here is your performance")
    st.write(f"{result['role']} · {result['mode']} interview")
    if result.get("score_notice"):
        st.info(result["score_notice"])
    score, analytics = st.columns([2, 1])
    with score:
        st.metric("Overall score", f"{round(result['overall_score'])} / 100")
    with analytics:
        if st.button("View performance analytics", type="primary", key="result-analytics"):
            set_page("analytics")
            st.rerun()
    summaries = st.columns(3)
    for column, title, key in zip(
        summaries,
        ("Strengths", "Areas to improve", "Topics to revise"),
        ("strengths", "improvement_areas", "topics_to_revise"),
    ):
        with column:
            st.markdown(f"**{title}**")
            for item in result.get(key, []):
                st.write(f"• {item}")
    st.subheader("Assessment and recommendations")
    st.write(result.get("assessment", ""))
    for recommendation in result.get("recommendations", []):
        st.write(f"• {recommendation}")
    st.subheader("Answer-by-answer evaluation")
    for index, evaluation in enumerate(result.get("question_evaluations", []), start=1):
        with st.expander(f"Question {index} · {round(evaluation['total_score'])}/100"):
            st.markdown(f"**{evaluation['question']}**")
            st.markdown("**Your answer**")
            st.write(evaluation["answer"])
            criteria = st.columns(len(evaluation.get("criterion_scores", [])) or 1)
            for column, criterion in zip(criteria, evaluation.get("criterion_scores", [])):
                with column:
                    st.metric(criterion["name"], f"{round(criterion['score'])}%")
            st.markdown("**Feedback**")
            st.write(evaluation["feedback"])
            if evaluation.get("strengths"):
                st.markdown("**Strengths identified**")
                for strength in evaluation["strengths"]:
                    st.write(f"• {strength}")
            if evaluation.get("improvements"):
                st.markdown("**Areas to improve**")
                for improvement in evaluation["improvements"]:
                    st.write(f"• {improvement}")
            if evaluation.get("suggested_answer"):
                st.markdown("**Suggested improved answer**")
                st.write(evaluation["suggested_answer"])
    dashboard, retake = st.columns(2)
    with dashboard:
        if st.button("Back to dashboard"):
            set_page("dashboard")
            st.rerun()
    with retake:
        if st.button("Practice again", type="primary"):
            st.session_state.active_interview = None
            st.session_state.resume_analysis = None
            set_page("setup")
            st.rerun()


def run_app() -> None:
    page = st.session_state.page
    if page == "home":
        render_home()
    elif page in {"login", "signup"}:
        render_auth(page)
    elif page == "dashboard":
        render_dashboard()
    elif page == "setup":
        render_setup()
    elif page == "resume":
        render_resume()
    elif page == "analysis":
        render_analysis()
    elif page == "mode":
        render_mode()
    elif page == "interview":
        render_interview()
    elif page == "result":
        render_result()
    elif page == "analytics":
        render_analytics()
    else:
        set_page("home")
        st.rerun()


run_app()
