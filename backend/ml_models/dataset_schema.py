"""
Dataset Schema and Human-Annotation Plan (Supervised ML Readiness).

STATUS:
No labelled historical learner dataset for Web and Mobile Application
Development is currently present in this repository.

Policy:
- Do NOT fabricate datasets or report metrics from synthetic data as real
  model performance.
- Keep the deterministic rule-based error diagnosis + Corbett-Anderson BKT +
  explainable diagnostic inference engine as the active production baseline.
- Use this schema only when collecting, anonymizing, and human-annotating
  real learner submission/assessment logs to evaluate or train future models.
"""

from datetime import datetime
from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field

from ml_models.schemas import DiagnosisState


class LabelledDiagnosticRecord(BaseModel):
    """
    Annotation record schema for future supervised diagnostic evaluation
    (e.g. Decision Tree / Random Forest error-pattern or gap classifiers)
    once sufficient human-reviewed learner data is collected.
    """

    record_id: str
    anonymized_student_id: str
    course_id: str = "web_mobile_app_dev"
    concept_id: str
    task_id: str
    evidence_type: Literal["conceptual", "practical"]
    is_correct: bool
    was_assisted: bool
    error_codes_observed: List[str] = Field(default_factory=list)
    distinct_tasks_count: int = Field(..., ge=1)
    independent_attempts_count: int = Field(..., ge=0)
    independent_correct_rate: Optional[float] = Field(default=None, ge=0.0, le=1.0)

    # Human-annotated ground truth labels
    annotated_diagnosis_state: DiagnosisState
    annotated_error_category: Optional[str] = None
    confirmed_misconception_code: Optional[str] = None
    annotator_id: str
    inter_annotator_agreement_kappa: Optional[float] = Field(default=None, ge=-1.0, le=1.0)
    annotation_notes: str = ""
    is_synthetic: bool = False  # Must remain False for empirical evaluation datasets
    annotated_at: datetime


ANNOTATION_PLAN_METADATA: Dict[str, object] = {
    "active_baseline": "deterministic_rules_plus_bkt_plus_explainable_inference",
    "supervised_model_enabled": False,
    "reason": "No representative human-labelled Web & Mobile learner dataset exists yet.",
    "minimum_recommended_samples_per_concept": 100,
    "minimum_distinct_learners": 30,
    "minimum_inter_annotator_kappa": 0.75,
    "required_split_strategy": "student_grouped_stratified_split",
    "prohibited_practices": [
        "Training on synthetic examples and reporting metrics as real accuracy/F1",
        "Using completion time as a direct ability label",
        "Splitting attempts from the same student across train and test sets",
    ],
}
