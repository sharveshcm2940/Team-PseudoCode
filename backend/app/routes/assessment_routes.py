"""
Server-side grading for question-style assessment items.
The browser only sends the learner's choice; the answer key never leaves the server.
"""

import json
import re
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.content.assessment_items import QUESTION_FORMATS
from app.core.config import settings
from app.core.auth import get_auth_learner_id, resolve_learner
from app.core.database import get_db
from app.crud.crud_skill_state import learner_skill_state
from app.models.activity import Activity
from app.models.assessment import Assessment
from app.models.assessment_session import AssessmentSession
from app.models.attempt import Attempt
from app.models.subject import Subject
from app.schemas.assessment_answer import AnswerRequest, AnswerResult, SessionState, StartSessionRequest
from app.utilities.exceptions import AppException, ResourceNotFoundException
from app.utilities.response import ApiResponse, success_response

router = APIRouter()


def _normalize(text: str) -> str:
    t = re.sub(r"[\s,;]+", " ", (text or "").strip().lower())
    return t.strip(" .\"'`")


def grade(spec: dict, selected: list, text: str | None) -> Tuple[bool, float]:
    fmt = spec["format"]
    if fmt == "output_prediction":
        ok = _normalize(text or "") in {_normalize(a) for a in spec.get("accepted", [])}
        return ok, 100.0 if ok else 0.0
    correct = set(spec.get("correct", []))
    valid_ids = {o["id"] for o in spec.get("options", [])}
    chosen = {s for s in selected if s in valid_ids}
    if not spec.get("multi", fmt == "multi_select"):
        ok = len(chosen) == 1 and chosen == correct
        return ok, 100.0 if ok else 0.0
    # multi-select: exact match is correct; score gives partial credit for right minus wrong picks
    ok = chosen == correct
    raw = (len(chosen & correct) - len(chosen - correct)) / max(len(correct), 1)
    return ok, round(max(0.0, raw) * 100.0, 1)


@router.post("/answer", response_model=ApiResponse[AnswerResult], summary="Submit an answer to a question item")
def submit_answer(payload: AnswerRequest, db: Session = Depends(get_db), auth_id: Optional[int] = Depends(get_auth_learner_id)):
    payload.learner_id = resolve_learner(auth_id, payload.learner_id)
    activity = db.query(Activity).filter(Activity.id == payload.problem_id, Activity.is_active == True).first()  # noqa: E712
    if not activity:
        raise ResourceNotFoundException("Activity", payload.problem_id)
    if activity.activity_type not in QUESTION_FORMATS:
        raise AppException("This activity is a coding task. Use /execution/submit.", status_code=400)
    if not payload.selected and not (payload.text or "").strip():
        raise AppException("Provide an answer before submitting.", status_code=422)

    spec = json.loads(activity.test_cases_json or "{}")
    now = datetime.now(timezone.utc)

    session = None
    if payload.session_id is not None:
        session = db.get(AssessmentSession, payload.session_id)
        if not session or session.student_id != payload.learner_id:
            raise ResourceNotFoundException("Session", payload.session_id)
        if session.finished_at is not None:
            raise AppException("This quiz session is already finished.", status_code=409)
        if now > _aware(session.deadline):
            _finish(session, now)
            db.commit()
            raise AppException("Time is up for this quiz session. Your earlier answers were kept.", status_code=409)
        answered = json.loads(session.answered_json or "{}")
        if str(activity.id) in answered:
            raise AppException("This question was already answered in this session.", status_code=409)

    is_correct, score = grade(spec, payload.selected, payload.text)

    attempt = Attempt(
        assessment_id=session.assessment_id if session else None,
        student_id=payload.learner_id,
        activity_id=activity.id,
        is_correct=is_correct,
        score=score,
        was_assisted=False,
        scaffolding_level_accessed=0,
        started_at=now,
        completed_at=now,
    )
    db.add(attempt)
    db.flush()
    state = learner_skill_state.record_attempt_outcome(
        db,
        student_id=payload.learner_id,
        topic_id=activity.topic_id,
        is_correct=is_correct,
        was_assisted=False,
        evidence_type="conceptual",
    )
    if session:
        answered[str(activity.id)] = is_correct
        session.answered_json = json.dumps(answered)
    db.commit()
    return success_response(
        data=AnswerResult(
            attempt_id=attempt.id,
            is_correct=is_correct,
            score=score,
            explanation=spec.get("explanation", ""),
            estimated_mastery=round(state.p_known, 4),
        ),
        message="Correct" if is_correct else "Not quite",
    )


# ---------------- timed quiz sessions ----------------

def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _finish(session: AssessmentSession, now: datetime) -> None:
    if session.finished_at is None:
        session.finished_at = now


def _state(session: AssessmentSession, now: datetime) -> SessionState:
    answered = json.loads(session.answered_json or "{}")
    remaining = max(0, int((_aware(session.deadline) - now).total_seconds()))
    return SessionState(
        session_id=session.id,
        time_limit_minutes=round((_aware(session.deadline) - _aware(session.started_at)).total_seconds() / 60),
        started_at=_aware(session.started_at).isoformat(),
        deadline=_aware(session.deadline).isoformat(),
        seconds_remaining=0 if session.finished_at else remaining,
        finished=session.finished_at is not None or remaining == 0,
        answered_activity_ids=sorted(int(k) for k in answered),
        correct_count=sum(1 for v in answered.values() if v),
        server_time=now.isoformat(),
    )


@router.post("/sessions", response_model=ApiResponse[SessionState], summary="Start a timed Quick Check session")
def start_session(payload: StartSessionRequest, db: Session = Depends(get_db), auth_id: Optional[int] = Depends(get_auth_learner_id)):
    payload.learner_id = resolve_learner(auth_id, payload.learner_id)
    """The time limit comes from server settings; the client cannot extend it."""
    now = datetime.now(timezone.utc)
    # Resume an unfinished, unexpired session instead of creating a second clock.
    open_session = (
        db.query(AssessmentSession)
        .filter(AssessmentSession.student_id == payload.learner_id, AssessmentSession.finished_at.is_(None))
        .order_by(AssessmentSession.id.desc())
        .first()
    )
    if open_session and _aware(open_session.deadline) > now:
        return success_response(data=_state(open_session, now), message="Resumed session")

    subject = db.query(Subject).filter(Subject.is_active == True).first()  # noqa: E712
    if not subject:
        raise AppException("No active course is configured.", status_code=409)
    assessment = db.query(Assessment).filter(Assessment.subject_id == subject.id, Assessment.title == "Quick Check").first()
    if not assessment:
        assessment = Assessment(
            subject_id=subject.id,
            title="Quick Check",
            assessment_type="unit_formative",
            time_limit_minutes=settings.QUIZ_TIME_LIMIT_MINUTES,
        )
        db.add(assessment)
        db.flush()
    session = AssessmentSession(
        student_id=payload.learner_id,
        assessment_id=assessment.id,
        started_at=now,
        deadline=now + timedelta(minutes=assessment.time_limit_minutes or settings.QUIZ_TIME_LIMIT_MINUTES),
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return success_response(data=_state(session, now), message="Session started")


@router.get("/sessions/{session_id}", response_model=ApiResponse[SessionState], summary="Session state and remaining time")
def get_session(session_id: int, learner_id: Optional[int] = None, db: Session = Depends(get_db), auth_id: Optional[int] = Depends(get_auth_learner_id)):
    learner_id = resolve_learner(auth_id, learner_id)
    session = db.get(AssessmentSession, session_id)
    if not session or session.student_id != learner_id:
        raise ResourceNotFoundException("Session", session_id)
    return success_response(data=_state(session, datetime.now(timezone.utc)), message="Session state")


@router.post("/sessions/{session_id}/finish", response_model=ApiResponse[SessionState], summary="Finish a session")
def finish_session(session_id: int, learner_id: Optional[int] = None, db: Session = Depends(get_db), auth_id: Optional[int] = Depends(get_auth_learner_id)):
    learner_id = resolve_learner(auth_id, learner_id)
    session = db.get(AssessmentSession, session_id)
    if not session or session.student_id != learner_id:
        raise ResourceNotFoundException("Session", session_id)
    now = datetime.now(timezone.utc)
    _finish(session, now)
    db.commit()
    return success_response(data=_state(session, now), message="Session finished")
