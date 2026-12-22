"""
Assessment session and faculty review models.

AssessmentSession: one learner's timed run of the Quick Check. The server owns the clock and the
list of answered items, so time limits and one-answer-per-item cannot be bypassed from the browser.
DiagnosisReview: a faculty decision about an automated finding (confirm or dismiss).
"""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from app.core.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class AssessmentSession(Base):
    __tablename__ = "assessment_sessions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_id = Column(Integer, ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True)
    started_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    deadline = Column(DateTime(timezone=True), nullable=False)
    finished_at = Column(DateTime(timezone=True), nullable=True)
    answered_json = Column(Text, default="{}", nullable=False)  # {activity_id: is_correct}


class DiagnosisReview(Base):
    __tablename__ = "diagnosis_reviews"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    rule_code = Column(String(80), nullable=False, index=True)
    decision = Column(String(20), nullable=False)  # CONFIRMED | DISMISSED
    note = Column(String(500), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class SubmissionVersion(Base):
    """Which version of the checks a submission was graded against, so past results stay explainable."""

    __tablename__ = "submission_versions"

    code_submission_id = Column(Integer, ForeignKey("code_submissions.id", ondelete="CASCADE"), primary_key=True)
    tests_sha256 = Column(String(64), nullable=False)
    grader = Column(String(40), nullable=False)  # e.g. static_html, static_css, runner_js, runner_sql
    recorded_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
