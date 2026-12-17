"""
Structured ML Subsystem Contracts and Schemas.

These Pydantic schemas define the reusable ML-side input and output contracts
for feature engineering, concept mastery estimation, diagnostic inference,
reassessment comparison, and Team 3 learning-priority handoff.

They do NOT modify backend-owned database models or FastAPI schemas.
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Literal, Optional, Union
from pydantic import BaseModel, Field, field_validator


class DiagnosisState(str, Enum):
    """Explainable concept-level diagnostic states."""

    STRONG = "STRONG"
    DEVELOPING = "DEVELOPING"
    KNOWLEDGE_GAP = "KNOWLEDGE_GAP"
    RECURRING_ERROR = "RECURRING_ERROR"
    POSSIBLE_MISCONCEPTION = "POSSIBLE_MISCONCEPTION"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class ReassessmentStatus(str, Enum):
    """Outcome of comparing pre- and post-reassessment learner evidence."""

    NOT_REASSESSED = "not_reassessed"
    IMPROVED = "improved"
    PERSISTENT_GAP = "persistent_gap"
    RECURRING_ERROR_RESOLVED = "recurring_error_resolved"
    MISCONCEPTION_RESOLVED = "misconception_resolved"
    MISCONCEPTION_CONFIRMED = "misconception_confirmed"
    INSUFFICIENT_FOLLOWUP = "insufficient_followup"


class AssessmentEvidenceEvent(BaseModel):
    """
    Normalized structured assessment evidence item for a single concept encounter.

    Notes:
    - `is_correct=None` represents missing or ungraded evidence (never treated as incorrect).
    - `time_spent_seconds` may be stored for telemetry traceability, but is NEVER
      used as a direct indicator of learner ability.
    """

    evidence_id: str
    student_id: Union[int, str]
    course_id: str = "web_mobile_app_dev"
    assessment_id: Optional[Union[int, str]] = None
    task_id: Optional[Union[int, str]] = None
    concept_id: str
    evidence_type: Literal["conceptual", "practical"] = "practical"
    is_correct: Optional[bool] = None
    partial_credit: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    passed_test_cases: Optional[int] = Field(default=None, ge=0)
    failed_test_cases: Optional[int] = Field(default=None, ge=0)
    rubric_scores: Dict[str, float] = Field(default_factory=dict)
    error_codes: List[str] = Field(default_factory=list)
    error_categories: List[str] = Field(default_factory=list)
    attempt_number: int = Field(default=1, ge=1)
    difficulty: str = "intermediate"
    was_assisted: bool = False
    hint_count: int = Field(default=0, ge=0)
    is_reassessment: bool = False
    is_delayed_retention: bool = False
    time_spent_seconds: Optional[float] = Field(default=None, ge=0.0)
    timestamp: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("evidence_id", "concept_id", "course_id")
    @classmethod
    def _non_empty_str(cls, value: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Identifier fields must be non-empty strings")
        return value.strip()

    @field_validator("difficulty")
    @classmethod
    def _normalize_difficulty(cls, value: str) -> str:
        normalized = (value or "intermediate").strip().lower()
        allowed = {"beginner", "easy", "intermediate", "medium", "advanced", "hard"}
        if normalized not in allowed:
            raise ValueError(f"Unsupported difficulty '{value}'; expected one of {sorted(allowed)}")
        return normalized

    @field_validator("rubric_scores")
    @classmethod
    def _validate_rubric_scores(cls, value: Dict[str, float]) -> Dict[str, float]:
        for criterion, score in value.items():
            if isinstance(score, bool) or not isinstance(score, (int, float)):
                raise TypeError(f"Rubric score for '{criterion}' must be numeric")
            if not 0.0 <= float(score) <= 1.0:
                raise ValueError(f"Rubric score for '{criterion}' must be between 0.0 and 1.0")
        return {k: float(v) for k, v in value.items()}


class ConceptFeatures(BaseModel):
    """Aggregated concept-linked evidence features preserving attempt provenance."""

    concept_id: str
    total_events: int
    valid_evidenced_attempts: int
    missing_evidence_count: int
    distinct_tasks_count: int
    conceptual_attempts: int
    conceptual_correct_rate: Optional[float] = None
    practical_attempts: int
    practical_correct_rate: Optional[float] = None
    independent_attempts: int
    independent_correct_count: int
    independent_correct_rate: Optional[float] = None
    assisted_attempts: int
    assisted_correct_count: int
    hint_exposed_attempts: int
    mean_partial_credit: Optional[float] = None
    passed_tests_total: int
    failed_tests_total: int
    error_code_counts: Dict[str, int] = Field(default_factory=dict)
    error_distinct_task_counts: Dict[str, int] = Field(default_factory=dict)
    recurring_error_codes: List[str] = Field(default_factory=list)
    error_category_counts: Dict[str, int] = Field(default_factory=dict)
    reassessment_attempts: int = 0
    reassessment_independent_correct: int = 0
    delayed_retention_attempts: int = 0
    delayed_retention_correct: int = 0
    recent_trend: Literal["improving", "declining", "stable", "insufficient"] = "insufficient"
    supporting_evidence_ids: List[str] = Field(default_factory=list)


class ConceptDiagnosticOutput(BaseModel):
    """
    Consistent, serializable ML diagnostic output for a single learner concept.

    Clearly separates BKT `mastery_estimate` from raw assessment scores
    (`raw_independent_score`, `raw_overall_score`).
    """

    student_id: Union[int, str]
    course_id: str = "web_mobile_app_dev"
    assessment_id: Optional[Union[int, str]] = None
    concept_id: str
    mastery_estimate: float = Field(..., ge=0.0, le=1.0)
    raw_independent_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    raw_overall_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    mastery_status: Literal["mastered", "in_progress", "not_started"]
    diagnosis_state: DiagnosisState
    error_category: Optional[str] = None
    confidence: float = Field(..., ge=0.0, le=1.0)
    evidence_count: int = Field(..., ge=0)
    supporting_evidence_ids: List[str] = Field(default_factory=list)
    reason: str
    recommended_priority: Literal["critical", "high", "medium", "low", "none"]
    reassessment_status: ReassessmentStatus = ReassessmentStatus.NOT_REASSESSED
    model_version: str
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    prerequisite_gaps: List[str] = Field(default_factory=list)
    bkt_details: Optional[Dict[str, Any]] = None


class ReassessmentComparison(BaseModel):
    """Before-vs-after diagnostic comparison across reassessment attempts."""

    concept_id: str
    before_state: DiagnosisState
    after_state: DiagnosisState
    before_mastery: float = Field(..., ge=0.0, le=1.0)
    after_mastery: float = Field(..., ge=0.0, le=1.0)
    mastery_delta: float
    before_independent_rate: Optional[float] = None
    after_independent_rate: Optional[float] = None
    reassessment_status: ReassessmentStatus
    improved_performance: bool
    persistent_knowledge_gap: bool
    resolved_recurring_errors: List[str] = Field(default_factory=list)
    remaining_recurring_errors: List[str] = Field(default_factory=list)
    misconception_status: Literal["none", "candidate", "confirmed", "resolved"] = "none"
    insufficient_followup_evidence: bool = False
    mastered_after_reassessment: bool = False
    reason: str
    supporting_evidence_ids: List[str] = Field(default_factory=list)


class LearningPriorityRecommendation(BaseModel):
    """
    Structured diagnostic priority handoff for Team 3 (teaching interventions).

    Identifies what needs attention and why, without generating lessons or full
    teaching plans.
    """

    concept_id: str
    concept_name: str
    priority: Literal["critical", "high", "medium", "low"]
    reason: str
    supporting_evidence_ids: List[str] = Field(default_factory=list)
    suggested_learning_focus: str
    reassessment_needed: bool
    diagnosis_state: DiagnosisState
    mastery_estimate: float = Field(..., ge=0.0, le=1.0)
    confidence: float = Field(..., ge=0.0, le=1.0)
