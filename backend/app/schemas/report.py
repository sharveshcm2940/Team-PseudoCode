"""
Schemas for learner attempt history, topic mastery and the knowledge-gap report.

The report separates observed facts (attempts, failed checks) from inferences
(diagnosis state, possible misconceptions). Inferences carry their evidence ids.
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class CourseSummary(BaseModel):
    course_id: str
    name: str
    description: Optional[str] = None
    module_count: int
    topic_count: int


class CourseTopic(BaseModel):
    id: int
    code: str
    name: str
    module_number: int
    module_title: str
    description: Optional[str] = None
    difficulty_level: str
    order_index: int
    prerequisite_codes: List[str] = Field(default_factory=list)
    activity_ids: List[int] = Field(default_factory=list)


class CourseTopicsResponse(BaseModel):
    course_id: str
    course_name: str
    topics: List[CourseTopic]


class AttemptHistoryItem(BaseModel):
    attempt_id: int
    activity_id: Optional[int] = None
    activity_title: Optional[str] = None
    topic_code: Optional[str] = None
    topic_name: Optional[str] = None
    is_correct: bool
    score: float
    status: Optional[str] = None
    tests_passed: Optional[int] = None
    total_tests: Optional[int] = None
    was_assisted: bool
    completed_at: Optional[datetime] = None


class AttemptHistoryPage(BaseModel):
    items: List[AttemptHistoryItem]
    total: int
    limit: int
    offset: int


class TopicMastery(BaseModel):
    topic_id: int
    topic_code: str
    topic_name: str
    module_title: str
    estimated_mastery: float = Field(description="BKT estimate in [0, 1]. An estimate, not a grade.")
    total_attempts: int
    independent_successes: int
    assisted_successes: int
    updated_at: Optional[datetime] = None


class MasteryResponse(BaseModel):
    learner_id: int
    topics: List[TopicMastery]


class ConceptFinding(BaseModel):
    concept_id: str = Field(description="Stable concept identifier (same as topic_code)")
    model_version: str = ""
    topic_id: int
    topic_code: str
    topic_name: str
    module_title: str
    diagnosis_state: str = Field(
        description="STRONG | DEVELOPING | NEEDS_ATTENTION | INSUFFICIENT_EVIDENCE"
    )
    estimated_mastery: float
    evidence_count: int
    independent_successes: int
    trend: str = Field(description="UP | DOWN | FLAT | NONE based on last attempts")
    first_score: Optional[float] = None
    latest_score: Optional[float] = None
    change: str = Field(default="NONE", description="IMPROVED | DECLINED | UNCHANGED | NONE (needs 2+ attempts)")
    supporting_attempt_ids: List[int] = Field(default_factory=list)
    recommended_priority: Optional[str] = None


class ErrorFinding(BaseModel):
    concept_id: Optional[str] = None
    model_version: str = ""
    rule_code: str
    name: str
    category: Optional[str] = None
    topic_code: Optional[str] = None
    diagnosis_state: str = Field(description="ONE_OFF_ERROR | RECURRING_ERROR | POSSIBLE_MISCONCEPTION")
    occurrences: int
    distinct_activities: int
    confidence: str = Field(description="low | moderate (rule-specificity label, not a probability)")
    explanation: str
    suggested_remedy: str
    supporting_attempt_ids: List[int]
    reassessment_status: str = Field(description="PENDING | IMPROVED | PERSISTENT")
    faculty_review: Optional[str] = Field(default=None, description="CONFIRMED | DISMISSED, set by faculty")
    faculty_note: Optional[str] = None


class NextPriority(BaseModel):
    topic_code: str
    topic_name: str
    priority: str
    reason: str


class KnowledgeGapReport(BaseModel):
    learner_id: int
    generated_at: datetime
    diagnostic_version: str
    attempt_count: int
    assessment_score: Optional[float] = Field(
        default=None, description="Mean of the latest score per activity. Distinct from mastery."
    )
    concepts: List[ConceptFinding]
    errors: List[ErrorFinding]
    next_priorities: List[NextPriority]


class ReviewRequest(BaseModel):
    rule_code: str = Field(min_length=1, max_length=80)
    decision: str = Field(pattern="^(CONFIRMED|DISMISSED)$")
    note: Optional[str] = Field(default=None, max_length=500)


class ClassStudentRow(BaseModel):
    learner_id: int
    student_id: str
    attempts: int
    avg_estimated_mastery: Optional[float] = None
    needs_attention_topics: int
    possible_misconceptions: int


class ClassTopicRow(BaseModel):
    topic_code: str
    topic_name: str
    learners_attempted: int
    avg_estimated_mastery: Optional[float] = None
    learners_needing_attention: int


class ClassGapRow(BaseModel):
    rule_code: str
    name: str
    learners_affected: int
    total_occurrences: int


class FacultyOverview(BaseModel):
    generated_at: datetime
    learner_count: int
    students: List[ClassStudentRow]
    topics: List[ClassTopicRow]
    recurring_gaps: List[ClassGapRow]
