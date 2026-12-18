"""
Course and topic configuration routes.
Gives the frontend one authoritative list of topic ids, modules, prerequisites and activities.
"""

from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.activity import Activity
from app.models.prerequisite import Prerequisite
from app.models.subject import Subject
from app.models.topic import Topic
from app.models.unit import Unit
from app.schemas.report import CourseSummary, CourseTopic, CourseTopicsResponse
from app.utilities.exceptions import ResourceNotFoundException
from app.utilities.response import ApiResponse, success_response

router = APIRouter()


@router.get("", response_model=ApiResponse[List[CourseSummary]], summary="List available courses")
def list_courses(db: Session = Depends(get_db)):
    out = []
    for s in db.query(Subject).filter(Subject.is_active == True).all():  # noqa: E712
        unit_ids = [u.id for u in s.units]
        topic_count = db.query(Topic).filter(Topic.unit_id.in_(unit_ids)).count() if unit_ids else 0
        out.append(
            CourseSummary(
                course_id=s.code,
                name=s.name,
                description=s.description,
                module_count=len(unit_ids),
                topic_count=topic_count,
            )
        )
    return success_response(data=out, message=f"Retrieved {len(out)} course(s)")


@router.get("/{course_id}/topics", response_model=ApiResponse[CourseTopicsResponse], summary="Topics, prerequisites and activities for a course")
def get_course_topics(course_id: str, db: Session = Depends(get_db)):
    subject = db.query(Subject).filter(Subject.code == course_id).first()
    if not subject:
        raise ResourceNotFoundException("Course", course_id)

    units = {u.id: u for u in subject.units}
    topics = (
        db.query(Topic)
        .filter(Topic.unit_id.in_(list(units)))
        .all()
        if units
        else []
    )
    topics.sort(key=lambda t: (units[t.unit_id].unit_number, t.order_index))
    topic_by_id = {t.id: t for t in topics}

    prereqs: dict[int, list[str]] = {}
    for p in db.query(Prerequisite).filter(Prerequisite.topic_id.in_(list(topic_by_id) or [0])).all():
        pt = topic_by_id.get(p.prerequisite_topic_id) or db.get(Topic, p.prerequisite_topic_id)
        if pt:
            prereqs.setdefault(p.topic_id, []).append(pt.code)

    activities: dict[int, list[int]] = {}
    for a in db.query(Activity).filter(Activity.is_active == True, Activity.topic_id.in_(list(topic_by_id) or [0])).all():  # noqa: E712
        activities.setdefault(a.topic_id, []).append(a.id)

    items = [
        CourseTopic(
            id=t.id,
            code=t.code,
            name=t.name,
            module_number=units[t.unit_id].unit_number,
            module_title=units[t.unit_id].title,
            description=t.description,
            difficulty_level=t.difficulty_level,
            order_index=t.order_index,
            prerequisite_codes=sorted(prereqs.get(t.id, [])),
            activity_ids=sorted(activities.get(t.id, [])),
        )
        for t in topics
    ]
    return success_response(
        data=CourseTopicsResponse(course_id=subject.code, course_name=subject.name, topics=items),
        message=f"Retrieved {len(items)} topic(s)",
    )
