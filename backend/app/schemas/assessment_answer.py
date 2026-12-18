"""Schemas for answering MCQ / multiple-select / output-prediction questions."""

from typing import List, Optional
from pydantic import BaseModel, Field


class AnswerRequest(BaseModel):
    learner_id: int = 1
    problem_id: int
    selected: List[str] = Field(default_factory=list, max_length=10, description="Chosen option ids (mcq / multi_select)")
    text: Optional[str] = Field(default=None, max_length=200, description="Typed answer (output_prediction)")
    session_id: Optional[int] = Field(default=None, description="Timed Quick Check session, if any")


class AnswerResult(BaseModel):
    attempt_id: int
    is_correct: bool
    score: float = Field(description="0-100. Multi-select gives partial credit; correctness stays all-or-nothing.")
    explanation: str
    estimated_mastery: float


class StartSessionRequest(BaseModel):
    learner_id: int = 1


class SessionState(BaseModel):
    session_id: int
    time_limit_minutes: int
    started_at: str
    deadline: str
    seconds_remaining: int
    finished: bool
    answered_activity_ids: List[int]
    correct_count: int
    server_time: str
