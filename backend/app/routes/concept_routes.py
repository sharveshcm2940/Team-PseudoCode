"""
Curriculum and Concept/Topic routes for Web and Mobile Application Development.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.auth import get_auth_learner_id, resolve_learner
from app.core.database import get_db
from app.models.topic import Topic
from app.models.unit import Unit
from app.models.activity import Activity
from app.models.learner_skill_state import LearnerSkillState
from app.schemas.concept import ConceptWithProblemCount
from app.utilities.response import ApiResponse, success_response

router = APIRouter()


@router.get("", response_model=ApiResponse[List[ConceptWithProblemCount]], summary="List all Web & Mobile curriculum concepts")
def get_topics(
    learner_id: Optional[int] = Query(default=None, description="Student ID to overlay current mastery status"),
    db: Session = Depends(get_db),
    auth_id: Optional[int] = Depends(get_auth_learner_id),
):
    """
    Returns list of all syllabus topics with activity count and student's current BKT mastery probability.
    """
    learner_id = resolve_learner(auth_id, learner_id)
    topics = db.query(Topic).join(Unit).order_by(Unit.unit_number, Topic.order_index).all()

    # Fetch learner knowledge states
    k_states = {
        ks.topic_id: ks.p_known
        for ks in db.query(LearnerSkillState).filter(LearnerSkillState.student_id == learner_id).all()
    }

    # Count activities per topic
    activity_counts = dict(
        db.query(Activity.topic_id, func.count(Activity.id))
        .filter(Activity.is_active == True)
        .group_by(Activity.topic_id)
        .all()
    )

    result = []
    for t in topics:
        unit_name = t.unit.title if t.unit else "General"
        result.append(
            ConceptWithProblemCount(
                id=t.id,
                unit_id=t.unit_id,
                code=t.code,
                name=t.name,
                category=unit_name,
                description=t.description,
                difficulty_level=t.difficulty_level,
                order_index=t.order_index,
                problem_count=activity_counts.get(t.id, 0),
                current_mastery_p=k_states.get(t.id, 0.20),
            )
        )

    return success_response(data=result, message=f"Retrieved {len(result)} curriculum topics")
