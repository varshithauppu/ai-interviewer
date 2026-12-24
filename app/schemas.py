from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class CandidateCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    email: str | None = Field(default=None, max_length=320)


class CandidateOut(BaseModel):
    id: str
    name: str
    email: str | None = None
    created_at: datetime


class AccountCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=128)


class AccountLogin(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=128)


class InterviewCreate(BaseModel):
    candidate_id: str
    role: str = Field(min_length=1, max_length=200)


class InterviewOut(BaseModel):
    id: str
    candidate_name: str
    role: str
    status: str
    mode: str | None = None
    overall_score: float | None = None


class InterviewCreateOut(InterviewOut):
    owner_token: str


class ResumeAnalysisOut(BaseModel):
    summary: str = ""
    skills: list[str] = []
    education: list[dict[str, Any]] = []
    experience: list[dict[str, Any]] = []
    projects: list[dict[str, Any]] = []
    certifications: list[str] = []
    soft_skills: list[str] = []
    tools: list[str] = []
    potential_areas_to_ask: list[str] = []
    missing_or_unclear_information: list[str] = []


class ModeCreate(BaseModel):
    mode: str = Field(pattern="^(text|video)$")


class AnswerCreate(BaseModel):
    question_id: str
    answer_text: str = Field(min_length=1, max_length=5000)


class QuestionOut(BaseModel):
    id: str
    text: str
    category: str
    sequence_number: int
    total: int


class AnswerOut(BaseModel):
    question_id: str
    saved: bool


class CriterionOut(BaseModel):
    name: str
    score: float
    weight: int


class EvaluationOut(BaseModel):
    question_id: str
    question: str
    answer: str
    criterion_scores: list[CriterionOut]
    total_score: float
    feedback: str


class ResultOut(BaseModel):
    candidate_name: str
    role: str
    interview_date: datetime
    mode: str
    overall_score: float
    question_evaluations: list[EvaluationOut]
    strengths: list[str]
    improvement_areas: list[str]
    topics_to_revise: list[str]
    recommendations: list[str]
    assessment: str
