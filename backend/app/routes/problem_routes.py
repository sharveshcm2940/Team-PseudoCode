"""
Activity and Problem Workspace routes for Web and Mobile Application Development.
"""

import json
from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.activity import Activity
from app.models.topic import Topic
from app.content.assessment_items import QUESTION_FORMATS
from app.schemas.problem import ProblemDetail, ProblemSummary, QuestionOption, QuestionSpec, TestCaseItem
from app.utilities.exceptions import ResourceNotFoundException
from app.utilities.response import ApiResponse, success_response

router = APIRouter()


def _infer_activity_language(activity_obj: Activity, topic_code: Optional[str]) -> str:
    template = (activity_obj.starter_template or "").lower()
    if "language: css" in template or (topic_code and topic_code.startswith("css_")):
        return "css"
    if "language: javascript" in template or (
        topic_code and topic_code in ("js_variables_functions", "js_control_flow_arrays", "dom_manipulation", "event_handling", "form_validation", "async_js_rest_apis", "browser_apis")
    ):
        return "javascript"
    if topic_code == "databases_sql":
        return "sql"
    return "html"


@router.get("", response_model=ApiResponse[List[ProblemSummary]], summary="List Web & Mobile activities/problems")
def list_problems(
    concept_id: Optional[int] = Query(default=None, description="Filter by topic ID"),
    db: Session = Depends(get_db),
):
    """Returns active Web & Mobile learning activities, optionally filtered by topic ID."""
    query = db.query(Activity).filter(Activity.is_active == True)
    if concept_id:
        query = query.filter(Activity.topic_id == concept_id)

    activities = query.all()
    topic_ids = [a.topic_id for a in activities]
    topics = {t.id: t.code for t in db.query(Topic).filter(Topic.id.in_(topic_ids)).all()} if topic_ids else {}

    summaries = [
        ProblemSummary(
            id=a.id,
            concept_id=a.topic_id,
            concept_code=topics.get(a.topic_id),
            title=a.title,
            slug=a.slug,
            difficulty=a.difficulty,
            is_active=a.is_active,
            activity_type=a.activity_type,
        )
        for a in activities
    ]

    return success_response(data=summaries, message=f"Retrieved {len(summaries)} activities")


@router.get("/{problem_id}", response_model=ApiResponse[ProblemDetail], summary="Get activity workspace details")
def get_problem_detail(problem_id: int, db: Session = Depends(get_db)):
    """Retrieves full activity details including starter template and visible checks."""
    activity_obj = db.query(Activity).filter(Activity.id == problem_id, Activity.is_active == True).first()
    if not activity_obj:
        raise ResourceNotFoundException("Activity", problem_id)

    topic_code = activity_obj.topic.code if activity_obj.topic else None
    language = _infer_activity_language(activity_obj, topic_code)
    starter = activity_obj.starter_template or ""

    if activity_obj.activity_type in QUESTION_FORMATS:
        spec = json.loads(activity_obj.test_cases_json or "{}")
        return success_response(
            data=ProblemDetail(
                id=activity_obj.id,
                concept_id=activity_obj.topic_id,
                concept_code=topic_code,
                title=activity_obj.title,
                slug=activity_obj.slug,
                difficulty=activity_obj.difficulty,
                language="text",
                description_md=activity_obj.description_md,
                sample_test_cases=[],
                is_active=activity_obj.is_active,
                activity_type=activity_obj.activity_type,
                question=QuestionSpec(
                    format=activity_obj.activity_type,
                    multi=bool(spec.get("multi", False)),
                    options=[QuestionOption(id=o["id"], text=o["text"]) for o in spec.get("options", [])],
                ),
            ),
            message="Question retrieved successfully",
        )

    raw_test_cases = json.loads(activity_obj.test_cases_json or "[]")
    public_cases = [
        TestCaseItem(
            id=tc["id"],
            input=tc["input"],
            expected_output=tc["expected"],
            is_hidden=tc.get("is_hidden", False),
            explanation=tc.get("explanation"),
        )
        for tc in raw_test_cases
        if not tc.get("is_hidden", False)
    ]

    detail = ProblemDetail(
        id=activity_obj.id,
        concept_id=activity_obj.topic_id,
        concept_code=topic_code,
        title=activity_obj.title,
        slug=activity_obj.slug,
        difficulty=activity_obj.difficulty,
        language=language,
        description_md=activity_obj.description_md,
        starter_code=starter,
        starter_code_java=starter,
        sample_test_cases=public_cases,
        is_active=activity_obj.is_active,
        activity_type=activity_obj.activity_type,
    )

    return success_response(data=detail, message="Activity details retrieved successfully")
