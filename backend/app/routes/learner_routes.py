"""
Student profile and cognitive mastery analytics routes.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.auth import get_auth_learner_id, resolve_learner
from app.core.database import get_db
from app.models.activity import Activity
from app.models.attempt import Attempt
from app.models.code_submission import CodeSubmission
from app.models.student import Student
from app.models.topic import Topic
from app.models.unit import Unit
from app.models.learner_skill_state import LearnerSkillState
from app.schemas.learner import (
    LearnerProfileResponse,
    LearnerResponse,
    ConceptMasterySummary,
)
from app.schemas.report import (
    AttemptHistoryItem,
    AttemptHistoryPage,
    KnowledgeGapReport,
    MasteryResponse,
    TopicMastery,
)
from app.services.report_service import build_report
from app.utilities.response import ApiResponse, success_response
from app.utilities.exceptions import ResourceNotFoundException

router = APIRouter()


@router.get("/{learner_id}/profile", response_model=ApiResponse[LearnerProfileResponse], summary="Get student mastery profile")
def get_learner_profile(learner_id: int, db: Session = Depends(get_db), auth_id: Optional[int] = Depends(get_auth_learner_id)):
    learner_id = resolve_learner(auth_id, learner_id)
    """
    Returns student profile along with BKT cognitive mastery values across all syllabus units.
    Avoids collapsing mastery into a single score.
    """
    student_obj = db.query(Student).filter(Student.id == learner_id).first()
    if not student_obj and settings.AUTH_REQUIRED:
        raise ResourceNotFoundException("Learner", learner_id)
    if not student_obj:
        # Legacy (AUTH_REQUIRED=false) mode: create a candidate record if none exists yet
        student_obj = Student(
            external_id=f"WM00{learner_id}",
            full_name="Enrolled Candidate",
            email=f"candidate{learner_id}@engineering.edu",
            is_active=True,
        )
        db.add(student_obj)
        db.commit()
        db.refresh(student_obj)

    topics = db.query(Topic).join(Unit).order_by(Unit.unit_number, Topic.order_index).all()
    k_states = {
        ks.topic_id: ks
        for ks in db.query(LearnerSkillState).filter(LearnerSkillState.student_id == student_obj.id).all()
    }

    overview = []
    total_mastery = 0.0

    for t in topics:
        ks = k_states.get(t.id)
        p_val = ks.p_known if ks else 0.20
        total_mastery += p_val

        overview.append(
            ConceptMasterySummary(
                concept_id=t.id,
                concept_code=t.code,
                concept_name=t.name,
                category=t.unit.title if t.unit else "General",
                p_known=round(p_val, 4),
                mastery_percentage=round(p_val * 100.0, 1),
                total_attempts=ks.total_attempts if ks else 0,
                successful_attempts=(ks.independent_success_count + ks.assisted_success_count) if ks else 0,
            )
        )

    avg_mastery = round((total_mastery / len(topics)) * 100.0, 1) if topics else 0.0

    profile = LearnerProfileResponse(
        learner=LearnerResponse(
            id=student_obj.id,
            student_id=student_obj.external_id,
            full_name=student_obj.full_name,
            email=student_obj.email,
            semester=3,
            created_at=student_obj.created_at,
        ),
        mastery_overview=overview,
        overall_mastery_index=avg_mastery,
    )

    return success_response(data=profile, message="Learner mastery profile retrieved")


@router.get("/{learner_id}/mastery", response_model=ApiResponse[MasteryResponse], summary="Estimated mastery per topic")
def get_learner_mastery(learner_id: int, db: Session = Depends(get_db), auth_id: Optional[int] = Depends(get_auth_learner_id)):
    learner_id = resolve_learner(auth_id, learner_id)
    """Per-topic BKT estimates. These are estimates from attempt history, not grades."""
    topics = db.query(Topic).join(Unit).order_by(Unit.unit_number, Topic.order_index).all()
    states = {s.topic_id: s for s in db.query(LearnerSkillState).filter(LearnerSkillState.student_id == learner_id).all()}
    items = []
    for t in topics:
        s = states.get(t.id)
        items.append(
            TopicMastery(
                topic_id=t.id,
                topic_code=t.code,
                topic_name=t.name,
                module_title=t.unit.title if t.unit else "General",
                estimated_mastery=round(s.p_known, 4) if s else 0.0,
                total_attempts=s.total_attempts if s else 0,
                independent_successes=s.independent_success_count if s else 0,
                assisted_successes=s.assisted_success_count if s else 0,
                updated_at=s.last_evaluated_at if s else None,
            )
        )
    return success_response(data=MasteryResponse(learner_id=learner_id, topics=items), message="Mastery estimates retrieved")


@router.get("/{learner_id}/attempts", response_model=ApiResponse[AttemptHistoryPage], summary="Paginated attempt history")
def get_learner_attempts(
    learner_id: int,
    topic_id: Optional[int] = Query(default=None, description="Filter by topic id"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth_id: Optional[int] = Depends(get_auth_learner_id),
):
    learner_id = resolve_learner(auth_id, learner_id)
    q = (
        db.query(Attempt, Activity)
        .join(Activity, Attempt.activity_id == Activity.id)
        .filter(Attempt.student_id == learner_id)
    )
    if topic_id is not None:
        q = q.filter(Activity.topic_id == topic_id)
    total = q.count()
    rows = q.order_by(Attempt.completed_at.desc(), Attempt.id.desc()).offset(offset).limit(limit).all()

    attempt_ids = [a.id for a, _ in rows]
    subs = db.query(CodeSubmission).filter(CodeSubmission.attempt_id.in_(attempt_ids)).all() if attempt_ids else []
    exec_by_attempt = {s.attempt_id: (s.execution_results[0] if s.execution_results else None) for s in subs}

    items = []
    for a, act in rows:
        ex = exec_by_attempt.get(a.id)
        items.append(
            AttemptHistoryItem(
                attempt_id=a.id,
                activity_id=act.id,
                activity_title=act.title,
                topic_code=act.topic.code if act.topic else None,
                topic_name=act.topic.name if act.topic else None,
                is_correct=a.is_correct,
                score=a.score,
                status=ex.status if ex else None,
                tests_passed=ex.tests_passed if ex else None,
                total_tests=ex.total_tests if ex else None,
                was_assisted=a.was_assisted,
                completed_at=a.completed_at,
            )
        )
    return success_response(
        data=AttemptHistoryPage(items=items, total=total, limit=limit, offset=offset),
        message=f"Retrieved {len(items)} of {total} attempt(s)",
    )


@router.get("/{learner_id}/report", response_model=ApiResponse[KnowledgeGapReport], summary="Knowledge-gap report")
def get_knowledge_gap_report(learner_id: int, db: Session = Depends(get_db), auth_id: Optional[int] = Depends(get_auth_learner_id)):
    learner_id = resolve_learner(auth_id, learner_id)
    """Evidence-linked concept findings, recurring errors and next diagnostic priorities."""
    return success_response(data=build_report(db, learner_id), message="Knowledge-gap report generated")
