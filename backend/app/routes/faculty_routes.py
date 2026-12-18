"""
Faculty-facing routes: class overview, individual reports, review of automated findings, CSV export.

Access: header `X-Faculty-Key` must equal FACULTY_API_KEY. If no key is configured, access is allowed only
in APP_ENV=development. There is no per-user login in this project yet.
Exports use the pseudonymous student id only (no names or emails).
"""

import csv
import hmac
import io
from collections import defaultdict
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Header
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models.assessment_session import DiagnosisReview
from app.models.student import Student
from app.schemas.report import (
    ClassGapRow,
    ClassStudentRow,
    ClassTopicRow,
    FacultyOverview,
    KnowledgeGapReport,
    ReviewRequest,
)
from app.services.report_service import build_report
from app.utilities.exceptions import AppException, ResourceNotFoundException
from app.utilities.response import ApiResponse, success_response


def require_faculty(x_faculty_key: Optional[str] = Header(default=None)) -> None:
    configured = settings.FACULTY_API_KEY
    if configured:
        if not x_faculty_key or not hmac.compare_digest(x_faculty_key, configured):
            raise AppException("Faculty access key required.", status_code=403)
        return
    if settings.APP_ENV.lower() != "development":
        raise AppException("Faculty access is not configured on this server.", status_code=403)


router = APIRouter(dependencies=[Depends(require_faculty)])


def _csv_cell(v) -> str:
    """Neutralise spreadsheet formula injection."""
    s = "" if v is None else str(v)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


@router.get("/overview", response_model=ApiResponse[FacultyOverview], summary="Class-level overview")
def overview(db: Session = Depends(get_db)):
    students = db.query(Student).filter(Student.is_active == True).order_by(Student.id).all()  # noqa: E712
    rows, topic_acc, gap_acc = [], defaultdict(lambda: {"name": "", "m": [], "att": 0, "need": 0}), {}
    for st in students:
        rep = build_report(db, st.id)
        practised = [c for c in rep.concepts if c.evidence_count > 0]
        for c in rep.concepts:
            if c.evidence_count > 0:
                a = topic_acc[c.topic_code]
                a["name"] = c.topic_name
                a["m"].append(c.estimated_mastery)
                a["att"] += 1
                a["need"] += 1 if c.diagnosis_state == "NEEDS_ATTENTION" else 0
        for e in rep.errors:
            g = gap_acc.setdefault(e.rule_code, {"name": e.name, "learners": set(), "occ": 0})
            g["learners"].add(st.id)
            g["occ"] += e.occurrences
        rows.append(
            ClassStudentRow(
                learner_id=st.id,
                student_id=st.external_id,
                attempts=rep.attempt_count,
                avg_estimated_mastery=round(sum(c.estimated_mastery for c in practised) / len(practised), 4) if practised else None,
                needs_attention_topics=sum(1 for c in rep.concepts if c.diagnosis_state == "NEEDS_ATTENTION"),
                possible_misconceptions=sum(1 for e in rep.errors if e.diagnosis_state == "POSSIBLE_MISCONCEPTION"),
            )
        )
    topics = [
        ClassTopicRow(
            topic_code=code,
            topic_name=a["name"],
            learners_attempted=a["att"],
            avg_estimated_mastery=round(sum(a["m"]) / len(a["m"]), 4),
            learners_needing_attention=a["need"],
        )
        for code, a in topic_acc.items()
    ]
    topics.sort(key=lambda t: t.avg_estimated_mastery)
    gaps = [
        ClassGapRow(rule_code=k, name=g["name"], learners_affected=len(g["learners"]), total_occurrences=g["occ"])
        for k, g in gap_acc.items()
    ]
    gaps.sort(key=lambda g: (-g.learners_affected, -g.total_occurrences))
    return success_response(
        data=FacultyOverview(
            generated_at=datetime.now(timezone.utc),
            learner_count=len(students),
            students=rows,
            topics=topics,
            recurring_gaps=gaps,
        ),
        message="Class overview generated",
    )


@router.get("/students/{learner_id}/report", response_model=ApiResponse[KnowledgeGapReport], summary="One learner's report")
def student_report(learner_id: int, db: Session = Depends(get_db)):
    if not db.get(Student, learner_id):
        raise ResourceNotFoundException("Student", learner_id)
    return success_response(data=build_report(db, learner_id), message="Report generated")


@router.post("/students/{learner_id}/reviews", response_model=ApiResponse[dict], summary="Confirm or dismiss an automated finding")
def review_finding(learner_id: int, payload: ReviewRequest, db: Session = Depends(get_db)):
    if not db.get(Student, learner_id):
        raise ResourceNotFoundException("Student", learner_id)
    db.add(DiagnosisReview(student_id=learner_id, rule_code=payload.rule_code, decision=payload.decision, note=payload.note))
    db.commit()
    return success_response(data={"rule_code": payload.rule_code, "decision": payload.decision}, message="Review recorded")


@router.get("/export.csv", summary="Per-student, per-topic CSV export (pseudonymous ids only)")
def export_csv(db: Session = Depends(get_db)):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["student_id", "topic_code", "diagnosis_state", "estimated_mastery", "evidence_count", "first_score", "latest_score", "change"])
    for st in db.query(Student).filter(Student.is_active == True).order_by(Student.id).all():  # noqa: E712
        for c in build_report(db, st.id).concepts:
            if c.evidence_count:
                w.writerow([_csv_cell(x) for x in (st.external_id, c.topic_code, c.diagnosis_state, c.estimated_mastery, c.evidence_count, c.first_score, c.latest_score, c.change)])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="class-export.csv"'},
    )
