import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, Header, HTTPException, UploadFile, File
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import (
    AnswerEvaluationDetails,
    Candidate,
    InterviewSession,
    InterviewQuestion,
    InterviewAnswer,
    AnswerEvaluation,
    InterviewRecommendations,
    User,
    UserSession,
)
from app.schemas import (
    AccountCreate,
    AccountLogin,
    CandidateCreate,
    CandidateOut,
    InterviewCreate,
    InterviewCreateOut,
    ModeCreate,
    AnswerCreate,
)
from app.services.groq import GroqService, GroqRateLimitError, QuestionGenerationError
from app.services.interview import fallback_resume_analysis, fallback_questions, fallback_evaluation
from app.services.analytics import calculate_skill_scores, build_local_recommendations
from app.services.resume import validate_pdf_upload, extract_pdf_text, save_private_resume
from app.services.scoring import WEIGHTS, clamp_score, weighted_score
from app.services.video import VideoService
from app.services.auth import create_session_token, hash_password, hash_session_token, verify_password


router = APIRouter(prefix="/api")
settings = get_settings()
groq = GroqService()
video = VideoService()
storage_dir = Path("data/resumes")
SESSION_LIFETIME = timedelta(days=30)


def clean_text_list(value: object, limit: int = 6) -> list[str]:
    if isinstance(value, str):
        values = [value]
    elif isinstance(value, list):
        values = value
    else:
        return []
    return [
        item.strip()[:1000]
        for item in values
        if isinstance(item, str) and item.strip()
    ][:limit]


def resolve_user(authorization: str | None, db: Session) -> User | None:
    if not authorization:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise HTTPException(401, "A valid account session is required.")
    user_session = db.scalar(
        select(UserSession).where(UserSession.token_hash == hash_session_token(token.strip()))
    )
    if user_session is None:
        raise HTTPException(401, "Your account session is invalid or has expired. Please log in again.")
    expiry = user_session.expires_at
    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)
    if expiry <= datetime.now(timezone.utc):
        db.delete(user_session)
        db.commit()
        raise HTTPException(401, "Your account session is invalid or has expired. Please log in again.")
    user = db.get(User, user_session.user_id)
    if user is None:
        raise HTTPException(401, "Your account session is invalid or has expired. Please log in again.")
    return user


def require_user(authorization: str | None, db: Session) -> User:
    user = resolve_user(authorization, db)
    if user is None:
        raise HTTPException(401, "Log in to access your account.")
    return user


def issue_session(user: User, db: Session) -> dict:
    token = create_session_token()
    expires_at = datetime.now(timezone.utc) + SESSION_LIFETIME
    db.add(UserSession(
        user_id=user.id,
        token_hash=hash_session_token(token),
        expires_at=expires_at,
    ))
    db.commit()
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_at": expires_at,
        "user": {"id": user.id, "name": user.name, "email": user.email},
    }


@router.post("/auth/register", status_code=201)
def register_account(payload: AccountCreate, db: Session = Depends(get_db)):
    name = payload.name.strip()
    email = payload.email.strip().lower()
    if not name:
        raise HTTPException(422, "Full name is required.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(422, "Enter a valid email address.")
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(409, "An account with this email already exists. Log in instead.")
    user = User(name=name, email=email, password_hash=hash_password(payload.password))
    db.add(user)
    try:
        db.flush()
        session = issue_session(user, db)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists. Log in instead.") from exc
    return session


@router.post("/auth/login")
def login_account(payload: AccountLogin, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Email or password is incorrect.")
    return issue_session(user, db)


@router.get("/auth/me")
def current_account(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    user = require_user(authorization, db)
    return {"id": user.id, "name": user.name, "email": user.email}


@router.post("/auth/logout")
def logout_account(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    if authorization:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() == "bearer" and token.strip():
            user_session = db.scalar(
                select(UserSession).where(UserSession.token_hash == hash_session_token(token.strip()))
            )
            if user_session is not None:
                db.delete(user_session)
                db.commit()
    return {"logged_out": True}


@router.get("/account/interviews")
def account_interviews(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    user = require_user(authorization, db)
    interviews = db.scalars(
        select(InterviewSession)
        .join(Candidate)
        .where(Candidate.account_id == user.id)
        .order_by(InterviewSession.created_at.desc())
        .limit(50)
    ).all()
    return [
        {
            **interview_out(interview),
            "owner_token": interview.owner_token,
            "created_at": interview.created_at,
            "completed_at": interview.completed_at,
            "question_count": len(interview.questions),
            "resume_analysis": interview.resume_analysis,
        }
        for interview in interviews
    ]


def require_owner(db: Session, interview_id: str, owner_token: str) -> InterviewSession:
    interview = db.get(InterviewSession, interview_id)
    if interview is None:
        raise HTTPException(404, "Interview session not found.")
    if interview.owner_token != owner_token:
        raise HTTPException(403, "You do not have access to this interview session.")
    return interview


def interview_out(interview: InterviewSession) -> dict:
    return {
        "id": interview.id,
        "candidate_name": interview.candidate.name,
        "role": interview.role,
        "status": interview.status,
        "mode": interview.interview_mode,
        "overall_score": interview.overall_score,
    }


@router.get("/interviews/{interview_id}")
def get_interview(
    interview_id: str,
    x_session_token: str = Header(..., alias="X-Session-Token"),
    db: Session = Depends(get_db),
):
    interview = require_owner(db, interview_id, x_session_token)
    return {
        **interview_out(interview),
        "created_at": interview.created_at,
        "completed_at": interview.completed_at,
        "resume_analysis": interview.resume_analysis,
    }


@router.post("/candidates", status_code=201)
def create_candidate(
    payload: CandidateCreate,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    user = resolve_user(authorization, db)
    name = payload.name.strip()
    if not name:
        raise HTTPException(422, "Candidate name is required.")
    email = payload.email.strip().lower() if payload.email else None
    candidate = Candidate(
        name=name,
        email=email or (user.email if user else None),
        account_id=user.id if user else None,
    )
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    return CandidateOut(id=candidate.id, name=candidate.name, email=candidate.email, created_at=candidate.created_at)


@router.post("/interviews", status_code=201)
def create_interview(
    payload: InterviewCreate,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    user = resolve_user(authorization, db)
    role = payload.role.strip()
    if not role:
        raise HTTPException(422, "Target role is required.")
    candidate = db.get(Candidate, payload.candidate_id)
    if candidate is None:
        raise HTTPException(404, "Candidate not found.")
    if candidate.account_id is not None and (user is None or candidate.account_id != user.id):
        raise HTTPException(403, "You do not have access to this candidate.")
    if candidate.account_id is None and user is not None:
        raise HTTPException(403, "This candidate is not connected to your account.")
    interview = InterviewSession(candidate_id=candidate.id, role=role)
    db.add(interview)
    db.commit()
    db.refresh(interview)
    return InterviewCreateOut(owner_token=interview.owner_token, **interview_out(interview))


@router.post("/interviews/{interview_id}/resume")
async def upload_resume(
    interview_id: str,
    file: UploadFile = File(...),
    x_session_token: str = Header(..., alias="X-Session-Token"),
    db: Session = Depends(get_db),
):
    interview = require_owner(db, interview_id, x_session_token)
    content = await file.read()
    max_bytes = settings.max_resume_size_mb * 1024 * 1024
    try:
        validate_pdf_upload(file.filename or "", file.content_type or "", content, max_bytes)
        resume_text = extract_pdf_text(content)
        try:
            analysis = groq.analyze_resume(resume_text)
        except RuntimeError as exc:
            if settings.groq_api_key:
                raise HTTPException(502, str(exc))
            analysis = fallback_resume_analysis(resume_text)
    except ValueError as exc:
        raise HTTPException(422, str(exc))

    path = save_private_resume(interview_id, content, storage_dir)
    interview.resume_file_path = path
    interview.resume_analysis = analysis
    interview.status = "processing"
    db.commit()
    db.refresh(interview)
    return {"analysis": analysis, "status": interview.status}


@router.get("/interviews/{interview_id}/resume-analysis")
def resume_analysis(interview_id: str, x_session_token: str = Header(..., alias="X-Session-Token"), db: Session = Depends(get_db)):
    interview = require_owner(db, interview_id, x_session_token)
    if interview.resume_analysis is None:
        raise HTTPException(409, "Resume has not been processed.")
    return interview.resume_analysis


@router.post("/interviews/{interview_id}/mode")
def select_mode(
    interview_id: str,
    payload: ModeCreate,
    x_session_token: str = Header(..., alias="X-Session-Token"),
    db: Session = Depends(get_db),
):
    interview = require_owner(db, interview_id, x_session_token)
    interview.interview_mode = payload.mode
    db.commit()
    return {"mode": payload.mode, "status": "ready"}


@router.post("/interviews/{interview_id}/start")
def start_interview(interview_id: str, x_session_token: str = Header(..., alias="X-Session-Token"), db: Session = Depends(get_db)):
    interview = require_owner(db, interview_id, x_session_token)
    if interview.resume_analysis is None:
        raise HTTPException(409, "Process a resume before starting.")
    if interview.interview_mode is None:
        raise HTTPException(409, "Select an interview mode first.")
    if interview.questions:
        interview.status = "in_progress"
        db.commit()
        return {"started": True, "question_count": len(interview.questions), "question_source": "saved"}

    count = max(1, min(settings.interview_question_count, 10))
    question_source = "ai"
    question_notice = ""
    try:
        generated = groq.generate_questions(interview.role, interview.resume_analysis, count)
    except QuestionGenerationError:
        generated = fallback_questions(interview.role, count)
        question_source = "fallback"
        question_notice = "The AI could not provide a complete question set, so built-in practice questions are being used."
    except GroqRateLimitError:
        generated = fallback_questions(interview.role, count)
        question_source = "fallback"
        question_notice = "The AI service is rate limited, so built-in practice questions are being used."
    except RuntimeError as exc:
        if settings.groq_api_key:
            raise HTTPException(502, str(exc))
        generated = fallback_questions(interview.role, count)
        question_source = "fallback"
        question_notice = "AI is not configured, so built-in practice questions are being used."

    for index, item in enumerate(generated, start=1):
        db.add(InterviewQuestion(
            session_id=interview.id,
            question_text=item["question"],
            category=item["category"],
            sequence_number=index,
        ))
    interview.status = "in_progress"
    db.commit()
    return {
        "started": True,
        "question_count": len(generated),
        "question_source": question_source,
        "question_notice": question_notice,
    }


@router.get("/interviews/{interview_id}/questions/current")
def current_question(interview_id: str, x_session_token: str = Header(..., alias="X-Session-Token"), db: Session = Depends(get_db)):
    interview = require_owner(db, interview_id, x_session_token)
    answered_ids = {q.id for q in interview.questions if q.answer is not None}
    remaining = [q for q in interview.questions if q.id not in answered_ids]
    total = len(interview.questions)
    if not remaining:
        if total:
            return {"complete": True, "question_count": total}
        raise HTTPException(409, "Start the interview before retrieving questions.")
    question = remaining[0]
    return {
        "complete": False,
        "id": question.id,
        "text": question.question_text,
        "category": question.category,
        "sequence_number": question.sequence_number,
        "total": total,
    }


@router.post("/interviews/{interview_id}/answers")
def submit_answer(
    interview_id: str,
    payload: AnswerCreate,
    x_session_token: str = Header(..., alias="X-Session-Token"),
    db: Session = Depends(get_db),
):
    interview = require_owner(db, interview_id, x_session_token)
    answer_text = payload.answer_text.strip()
    if not answer_text:
        raise HTTPException(422, "Answer cannot be empty.")
    question = db.get(InterviewQuestion, payload.question_id)
    if question is None or question.session_id != interview.id:
        raise HTTPException(404, "Question not found in this interview.")
    if question.answer is not None:
        if question.answer.answer_text != answer_text:
            raise HTTPException(409, "This question has already been answered.")
        return {"question_id": question.id, "saved": True}

    answer = InterviewAnswer(question_id=question.id, answer_text=answer_text)
    db.add(answer)
    db.commit()
    return {"question_id": question.id, "saved": True}


@router.post("/interviews/{interview_id}/video-session")
def create_video_session(interview_id: str, x_session_token: str = Header(..., alias="X-Session-Token"), db: Session = Depends(get_db)):
    interview = require_owner(db, interview_id, x_session_token)
    if interview.interview_mode != "video":
        raise HTTPException(409, "Video mode has not been selected.")
    return video.create_session(interview.id)


@router.post("/interviews/{interview_id}/complete")
def complete_interview(interview_id: str, x_session_token: str = Header(..., alias="X-Session-Token"), db: Session = Depends(get_db)):
    interview = require_owner(db, interview_id, x_session_token)
    if interview.status == "completed":
        return {"complete": True, "result_available": True}
    if not interview.questions:
        raise HTTPException(409, "No interview questions are available.")
    answered_questions = [q for q in interview.questions if q.answer is not None]
    if not answered_questions:
        raise HTTPException(409, "Submit at least one answer before generating results.")

    rate_limited = False
    for question in interview.questions:
        answer = question.answer
        if answer is None or answer.evaluation is not None:
            continue
        if rate_limited:
            data = fallback_evaluation(question.question_text, answer.answer_text)
        else:
            try:
                data = groq.evaluate_answer(
                    interview.role,
                    question.question_text,
                    answer.answer_text,
                    interview.resume_analysis or {},
                )
            except GroqRateLimitError:
                rate_limited = True
                data = fallback_evaluation(question.question_text, answer.answer_text)
            except RuntimeError as exc:
                if settings.groq_api_key:
                    raise HTTPException(502, str(exc))
                data = fallback_evaluation(question.question_text, answer.answer_text)

        scores = {
            "relevance": clamp_score(data.get("relevance_score")),
            "technical": clamp_score(data.get("technical_score")),
            "clarity": clamp_score(data.get("clarity_score")),
            "completeness": clamp_score(data.get("completeness_score")),
            "reasoning": clamp_score(data.get("reasoning_score")),
        }
        evaluation = AnswerEvaluation(
            answer=answer,
            relevance_score=scores["relevance"],
            technical_score=scores["technical"],
            clarity_score=scores["clarity"],
            completeness_score=scores["completeness"],
            reasoning_score=scores["reasoning"],
            total_score=weighted_score(scores),
            feedback=str(data.get("feedback") or "Keep practising with specific examples."),
        )
        db.add(evaluation)
        db.flush()
        db.add(AnswerEvaluationDetails(
            evaluation=evaluation,
            strengths=clean_text_list(data.get("strengths")),
            improvements=clean_text_list(data.get("improvement")),
            suggested_answer=(
                data.get("suggested_answer", "").strip()[:5000]
                if isinstance(data.get("suggested_answer"), str)
                else ""
            ),
        ))
        db.commit()

    evaluations = [q.answer.evaluation for q in interview.questions if q.answer is not None and q.answer.evaluation is not None]
    interview.overall_score = round(sum(item.total_score for item in evaluations) / len(evaluations), 1)
    interview.status = "completed"
    interview.completed_at = datetime.now(timezone.utc)
    db.commit()
    return {"complete": True, "result_available": True}


@router.get("/interviews/{interview_id}/result")
def get_result(interview_id: str, x_session_token: str = Header(..., alias="X-Session-Token"), db: Session = Depends(get_db)):
    interview = require_owner(db, interview_id, x_session_token)
    if interview.status != "completed" or interview.overall_score is None:
        raise HTTPException(409, "Interview results are not available yet.")

    question_evaluations = []
    strengths = []
    improvement_areas = []
    topics = []
    recommendations = []
    for question in interview.questions:
        answer = question.answer
        if answer is None or answer.evaluation is None:
            continue
        evaluation = answer.evaluation
        criterion_scores = [
            {"name": "Relevance", "score": evaluation.relevance_score, "weight": WEIGHTS["relevance"]},
            {"name": "Technical accuracy", "score": evaluation.technical_score, "weight": WEIGHTS["technical"]},
            {"name": "Clarity", "score": evaluation.clarity_score, "weight": WEIGHTS["clarity"]},
            {"name": "Completeness", "score": evaluation.completeness_score, "weight": WEIGHTS["completeness"]},
            {"name": "Practical reasoning", "score": evaluation.reasoning_score, "weight": WEIGHTS["reasoning"]},
        ]
        question_evaluations.append({
            "question_id": question.id,
            "question": question.question_text,
            "answer": answer.answer_text,
            "category": question.category,
            "criterion_scores": criterion_scores,
            "total_score": evaluation.total_score,
            "feedback": evaluation.feedback,
            "strengths": (
                evaluation.details.strengths
                if evaluation.details and evaluation.details.strengths
                else [
                    f"{item['name']} scored {item['score']:.0f}%."
                    for item in criterion_scores
                    if item["score"] >= 70
                ]
            ),
            "improvements": (
                evaluation.details.improvements
                if evaluation.details and evaluation.details.improvements
                else [
                    f"{item['name']} scored {item['score']:.0f}%."
                    for item in criterion_scores
                    if item["score"] < 70
                ]
            ),
            "suggested_answer": (
                evaluation.details.suggested_answer
                if evaluation.details and evaluation.details.suggested_answer
                else ""
            ),
        })

        if evaluation.total_score >= 70:
            strengths.append(question.category)
        else:
            improvement_areas.append(question.category)
        if evaluation.technical_score < 70:
            topics.append(interview.role)

    strengths = list(dict.fromkeys(strengths))
    improvement_areas = list(dict.fromkeys(improvement_areas))
    topics = list(dict.fromkeys(topics)) or [interview.role]
    recommendations = [
        "Use the STAR structure for behavioural answers: situation, task, action, result.",
        "Support claims with one concrete example from your resume or experience.",
        "Practise concise answers and then explain your reasoning step by step.",
    ]
    if interview.overall_score >= 80:
        assessment = "Strong practice performance. Refine concise delivery and keep examples evidence-based."
    elif interview.overall_score >= 60:
        assessment = "Solid foundation. Improve weaker areas with specific examples and stronger technical reasoning."
    else:
        assessment = "Useful practice baseline. Review the role fundamentals and build answers around concrete examples."

    local_estimate = any(
        item["feedback"].startswith("LOCAL PRACTICE ESTIMATE:")
        for item in question_evaluations
    )
    score_notice = None
    if local_estimate:
        score_notice = (
            "One or more answers use local practice estimates because AI scoring was unavailable. "
            "Treat those scores as practice guidance, not as AI-generated evaluations or a prediction "
            "of hiring success."
        )

    return {
        "candidate_name": interview.candidate.name,
        "role": interview.role,
        "interview_date": interview.completed_at or datetime.now(timezone.utc),
        "mode": interview.interview_mode or "text",
        "overall_score": interview.overall_score,
        "score_notice": score_notice,
        "question_evaluations": question_evaluations,
        "strengths": strengths or ["Complete, relevant responses"],
        "improvement_areas": improvement_areas or ["Polish delivery and maintain specificity"],
        "topics_to_revise": topics,
        "recommendations": recommendations,
        "assessment": assessment,
    }


@router.post("/interviews/{interview_id}/recommendations")
def interview_recommendations(
    interview_id: str,
    x_session_token: str = Header(..., alias="X-Session-Token"),
    db: Session = Depends(get_db),
):
    interview = require_owner(db, interview_id, x_session_token)
    if interview.status != "completed":
        raise HTTPException(409, "Complete the interview before requesting recommendations.")

    cached = db.get(InterviewRecommendations, interview.id)
    if cached is not None:
        return {
            "recommendations": cached.recommendations,
            "source": cached.source,
            "notice": cached.notice,
        }

    question_evaluations = []
    for question in interview.questions:
        answer = question.answer
        if answer is None or answer.evaluation is None:
            continue
        evaluation = answer.evaluation
        question_evaluations.append({
            "question": question.question_text,
            "category": question.category,
            "answer": answer.answer_text,
            "total_score": evaluation.total_score,
            "criterion_scores": [
                {"name": name, "score": score}
                for name, score in (
                    ("Relevance", evaluation.relevance_score),
                    ("Technical accuracy", evaluation.technical_score),
                    ("Clarity", evaluation.clarity_score),
                    ("Completeness", evaluation.completeness_score),
                    ("Practical reasoning", evaluation.reasoning_score),
                )
            ],
            "feedback": evaluation.feedback,
        })
    if not question_evaluations:
        raise HTTPException(409, "No evaluated answers are available for recommendations.")

    skill_scores = calculate_skill_scores(question_evaluations)
    source = "ai"
    notice = None
    try:
        recommendations = groq.generate_performance_recommendations(
            interview.role,
            question_evaluations,
        )
    except GroqRateLimitError as exc:
        recommendations = build_local_recommendations(skill_scores, question_evaluations)
        source = "practice"
        notice = f"{exc} Showing recommendations derived from your saved scores."
    except RuntimeError as exc:
        recommendations = build_local_recommendations(skill_scores, question_evaluations)
        source = "practice"
        notice = f"{exc} Showing recommendations derived from your saved scores."

    saved = InterviewRecommendations(
        interview_id=interview.id,
        recommendations=recommendations,
        source=source,
        notice=notice,
    )
    db.add(saved)
    db.commit()
    return {
        "recommendations": saved.recommendations,
        "source": saved.source,
        "notice": saved.notice,
    }


@router.delete("/interviews/{interview_id}", status_code=200)
def delete_interview(interview_id: str, x_session_token: str = Header(..., alias="X-Session-Token"), db: Session = Depends(get_db)):
    interview = require_owner(db, interview_id, x_session_token)
    if interview.resume_file_path:
        try:
            Path(interview.resume_file_path).unlink(missing_ok=True)
        except OSError:
            pass
    db.delete(interview)
    db.commit()
    return {"deleted": True}
