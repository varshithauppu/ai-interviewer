from __future__ import annotations

from typing import Any

import streamlit as st
from fastapi import FastAPI
from streamlit.errors import StreamlitSecretNotFoundError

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
) -> Any:
    headers: dict[str, str] = {}
    account = st.session_state.get("account")
    if account and not anonymous and not st.session_state.get("demo_mode"):
        headers["Authorization"] = f"Bearer {account['access_token']}"
    interview = st.session_state.get("active_interview")
    if interview and include_owner:
        headers["X-Session-Token"] = interview["owner_token"]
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
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


st.markdown(
    """
    <style>
      :root { --brand: #6558d3; --ink: #25233a; --muted: #6b6880; }
      [data-testid="stAppViewContainer"] { background: #faf9ff; color: var(--ink); }
      [data-testid="stHeader"] { background: rgba(250, 249, 255, .92); }
      .block-container { max-width: 1120px; padding-top: 1.5rem; padding-bottom: 3rem; }
      .brand-line { color: var(--brand); font-weight: 750; letter-spacing: -.02em; }
      .eyebrow { color: var(--brand); font-size: .82rem; font-weight: 700; letter-spacing: .11em; text-transform: uppercase; }
      .hero-card, .soft-card { background: white; border: 1px solid #ebe8fa; border-radius: 22px; padding: 1.5rem; }
      .hero-card { padding: 2.4rem; box-shadow: 0 18px 55px rgba(65, 54, 140, .08); }
      div[data-testid="stVerticalBlockBorderWrapper"] { background: white; border-color: #ebe8fa; border-radius: 22px; }
      .hero-card h1 { font-size: clamp(2.4rem, 5vw, 4.2rem); line-height: 1.04; letter-spacing: -.05em; color: var(--ink); }
      .hero-card p, .muted { color: var(--muted); }
      div.stButton > button[kind="primary"] { background: var(--brand); border-color: var(--brand); }
      div.stButton > button { border-radius: 12px; min-height: 2.8rem; }
      [data-testid="stMetric"] { background: white; border: 1px solid #ebe8fa; border-radius: 16px; padding: 1rem; }
      [data-testid="stExpander"] { background: white; border-radius: 14px; }
    </style>
    """,
    unsafe_allow_html=True,
)


def set_page(page: str) -> None:
    st.session_state.page = page


def render_topbar() -> None:
    brand, first_action, second_action = st.columns([5, 1, 1])
    with brand:
        st.markdown('<div class="brand-line">✦ AI Interviewer</div>', unsafe_allow_html=True)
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
    left, right = st.columns([1.25, 0.75], gap="large")
    with left:
        with st.container(border=True):
            st.markdown('<span class="eyebrow">Your personal AI interview coach</span>', unsafe_allow_html=True)
            st.title("Practice smarter. Interview better.")
            st.write(
                "Prepare with resume-based questions, practise at your own pace, "
                "and get a clear scorecard with actionable feedback."
            )
    with right:
        with st.container(border=True):
            st.subheader("A focused practice session")
            st.write("✦ Resume-tailored interview questions")
            st.write("✓ Text or video-provider mode with text fallback")
            st.write("▤ Weighted feedback and recommendations")

    st.write("")
    login, signup, demo = st.columns(3)
    with login:
        if st.button("Log in", use_container_width=True, key="home-login"):
            set_page("login")
            st.rerun()
    with signup:
        if st.button("Create account", type="primary", use_container_width=True, key="home-signup"):
            set_page("signup")
            st.rerun()
    with demo:
        if st.button("Try demo", use_container_width=True, key="home-demo"):
            st.session_state.account = None
            st.session_state.demo_mode = True
            set_page("setup")
            st.rerun()

    st.divider()
    st.subheader("How it works")
    steps = st.columns(4)
    for column, number, title, detail in zip(
        steps,
        ("01", "02", "03", "04"),
        ("Your details", "Resume analysis", "Interview practice", "Results"),
        (
            "Choose a candidate name and target role.",
            "Upload a text-based PDF resume.",
            "Answer role-specific questions in text or video-provider mode.",
            "Review your scores, feedback, and recommendations.",
        ),
    ):
        with column:
            st.markdown(f"### {number} · {title}")
            st.caption(detail)


def render_auth(page: str) -> None:
    render_topbar()
    is_signup = page == "signup"
    st.markdown(
        f'<div class="eyebrow">{"Get started for free" if is_signup else "Welcome back"}</div>',
        unsafe_allow_html=True,
    )
    st.title("Create your account" if is_signup else "Log in to your account")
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
            else:
                active["mode"] = "text"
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
    st.metric("Overall score", f"{round(result['overall_score'])} / 100")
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
    else:
        set_page("home")
        st.rerun()


run_app()
