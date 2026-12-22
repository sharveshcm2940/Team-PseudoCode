"""
Unified attempt endpoint: one request shape for code tasks and question items.

Backend decides correctness. The response carries the structured facts the frontend and Team 3 need:
correctness, estimated mastery, diagnosis codes, the recommended intervention and (optionally) tutor wording.
"""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.ai_tutor import HintRequest, tutor_orchestrator
from app.content.assessment_items import QUESTION_FORMATS
from app.content.web_misconceptions import get_default_web_rules
from app.core.auth import get_auth_learner_id, resolve_learner
from app.core.database import get_db
from app.intelligence.misconception_engine import MisconceptionEngine
from app.models.activity import Activity
from app.models.attempt import Attempt
from app.models.learner_skill_state import LearnerSkillState
from app.routes.assessment_routes import submit_answer
from app.routes.execution_routes import submit_code
from app.schemas.assessment_answer import AnswerRequest
from app.schemas.submission import CodeSubmissionRequest
from app.utilities.exceptions import ResourceNotFoundException
from app.utilities.response import ApiResponse, success_response

router = APIRouter()
_engine = MisconceptionEngine(rules=get_default_web_rules())

# Product configuration, not a universal truth: thresholds for the label shown next to the estimate.
MASTERED_AT, DEVELOPING_AT = 0.85, 0.40


class AttemptAnswer(BaseModel):
    code: Optional[str] = Field(default=None, max_length=50000)
    language: Optional[str] = None
    selected: List[str] = Field(default_factory=list, max_length=10)
    text: Optional[str] = Field(default=None, max_length=200)
    session_id: Optional[int] = None


class AttemptRequest(BaseModel):
    learner_id: Optional[int] = None
    activity_id: int
    answer: AttemptAnswer
    include_tutor: bool = False


class AttemptOutcome(BaseModel):
    attempt_id: int
    activity_id: int
    topic_code: Optional[str]
    correct: bool
    score: float
    mastery: Dict[str, Any]
    diagnosis: List[Dict[str, str]]
    intervention: Optional[Dict[str, Any]] = None
    tutor: Optional[Dict[str, Any]] = None
    evaluation: Dict[str, Any]


def _status(p: float) -> str:
    return "mastered" if p >= MASTERED_AT else "developing" if p >= DEVELOPING_AT else "emerging"


@router.post("", response_model=ApiResponse[AttemptOutcome], summary="Submit an attempt (code or question)")
async def create_attempt(
    payload: AttemptRequest,
    db: Session = Depends(get_db),
    auth_id: Optional[int] = Depends(get_auth_learner_id),
):
    learner_id = resolve_learner(auth_id, payload.learner_id)
    activity = db.query(Activity).filter(Activity.id == payload.activity_id, Activity.is_active == True).first()  # noqa: E712
    if not activity:
        raise ResourceNotFoundException("Activity", payload.activity_id)
    a = payload.answer
    diagnosis: List[Dict[str, str]] = []
    intervention = None
    code = ""

    if activity.activity_type in QUESTION_FORMATS:
        res = submit_answer(
            AnswerRequest(learner_id=learner_id, problem_id=activity.id, selected=a.selected, text=a.text, session_id=a.session_id),
            db,
            learner_id,
        ).data
        correct, score = res.is_correct, res.score
        evaluation: Dict[str, Any] = {"explanation": res.explanation}
    else:
        code = a.code or ""
        res = (
            await submit_code(
                CodeSubmissionRequest(learner_id=learner_id, problem_id=activity.id, code=code or " ", language=a.language or "html"),
                db,
                learner_id,
            )
        ).data
        correct, score = res.is_passed, (100.0 if res.is_passed else round(res.test_cases_passed / max(res.total_test_cases, 1) * 100, 1))
        intervention = res.triggered_intervention
        evaluation = {
            "status": res.status,
            "tests_passed": res.test_cases_passed,
            "total_tests": res.total_test_cases,
            "compile_error": res.compile_error,
            "runtime_error": res.runtime_error,
            "visible_results": [r.model_dump() for r in res.test_case_results],
        }
        if not correct:
            diagnosis = [
                {"code": d["rule_code"], "name": d["name"], "message": d["explanation"]}
                for d in _engine.diagnose(code=code, compiler_error=res.compile_error or "", runtime_error=res.runtime_error or "")
            ]

    attempt = (
        db.query(Attempt)
        .filter(Attempt.student_id == learner_id, Attempt.activity_id == activity.id)
        .order_by(Attempt.id.desc())
        .first()
    )
    state = (
        db.query(LearnerSkillState)
        .filter(LearnerSkillState.student_id == learner_id, LearnerSkillState.topic_id == activity.topic_id)
        .first()
    )
    p = state.p_known if state else 0.0

    tutor = None
    if payload.include_tutor and not correct and code:
        tier = (intervention or {}).get("recommended_tier") or 1
        t = await tutor_orchestrator.provide_scaffolded_hint(
            request=HintRequest(
                student_id=learner_id,
                activity_id=activity.id,
                topic_id=activity.topic_id,
                scaffold_level=min(max(int(tier), 1), 4),
                current_code=code,
                execution_status=evaluation.get("status"),
                compiler_error=evaluation.get("compile_error"),
                runtime_error=evaluation.get("runtime_error"),
            ),
            db=db,
        )
        tutor = {"explanation": t.content, "next_step": t.actionable_next_step, "provider": "ollama", "is_fallback": t.is_fallback}

    return success_response(
        data=AttemptOutcome(
            attempt_id=attempt.id if attempt else 0,
            activity_id=activity.id,
            topic_code=activity.topic.code if activity.topic else None,
            correct=correct,
            score=score,
            mastery={"probability": round(p, 4), "status": _status(p), "is_estimate": True},
            diagnosis=diagnosis,
            intervention=intervention,
            tutor=tutor,
            evaluation=evaluation,
        ),
        message="Correct" if correct else "Not yet",
    )
