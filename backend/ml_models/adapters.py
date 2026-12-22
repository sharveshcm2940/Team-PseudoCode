"""
Backend Compatibility Adapters for the ML Subsystem.

Provides pure-Python conversion helpers between backend data contracts
(e.g. `app/intelligence/bkt.py`, `app/models/learner_skill_state.py`,
`app/models/attempt.py`) and the ML package's Web & Mobile contracts.

This module does NOT import SQLAlchemy models, FastAPI routers, or modify
any backend-owned files.
"""

from typing import Any, Dict, Iterable, List, Optional

from ml_models.bkt import BKTResult, BayesianKnowledgeTracer, SkillParameters
from ml_models.schemas import AssessmentEvidenceEvent, ConceptDiagnosticOutput


def skill_parameters_from_backend_dict(data: Dict[str, Any]) -> SkillParameters:
    """
    Convert a backend `SkillParameters` or `LearnerSkillState` dict into an
    ML `SkillParameters` instance (`p_transit` -> `p_learn`).
    """
    return SkillParameters(
        p_init=data.get("p_init", data.get("p_known", 0.20)),
        p_learn=data.get("p_learn", data.get("p_transit", 0.15)),
        p_guess=data.get("p_guess", 0.15),
        p_slip=data.get("p_slip", 0.10),
        mastery_threshold=data.get("mastery_threshold", 0.85),
        is_calibrated=bool(data.get("is_calibrated", False)),
    )


def to_backend_bkt_update_dict(result: BKTResult) -> Dict[str, Any]:
    """
    Convert an ML `BKTResult` into the field names used by backend
    `app/intelligence/bkt.py` (`BKTUpdateResult`) and `app/schemas/intelligence.py`.
    """
    return {
        "skill_name": result.concept_id,
        "is_correct": result.is_correct,
        "prior_p_known": result.prior_probability,
        "posterior_p_known": result.posterior_probability,
        "next_prior_p_known": result.updated_probability,
        "mastery_percentage": round(result.updated_probability * 100.0, 1),
        "is_mastered": result.is_mastered,
        "evidence_weight": round(abs(result.updated_probability - result.prior_probability), 4),
    }


def apply_backend_skill_snapshot(
    tracer: BayesianKnowledgeTracer,
    snapshot: Dict[str, Any],
    concept_id_override: Optional[str] = None,
) -> None:
    """
    Hydrate a learner-concept state in `BayesianKnowledgeTracer` from a backend
    `LearnerSkillState`-shaped dict without touching the database.
    """
    learner_id = str(snapshot["student_id"])
    concept_id = concept_id_override or str(
        snapshot.get("concept_id")
        or snapshot.get("topic_code")
        or f"topic_{snapshot.get('topic_id', 'unknown')}"
    )
    params = skill_parameters_from_backend_dict(snapshot)
    if concept_id not in tracer.concept_parameters:
        tracer.register_concept(concept_id, params)

    state = tracer.get_concept_state(concept_id, learner_id=learner_id)
    p_known = float(snapshot.get("p_known", params.p_init))
    indep = int(snapshot.get("independent_success_count", 0))
    assisted = int(snapshot.get("assisted_success_count", 0))
    total = int(snapshot.get("total_attempts", indep + assisted))

    state.estimated_mastery = p_known
    state.last_posterior = p_known
    state.evidence_count = total
    state.correct_count = indep + assisted
    state.incorrect_count = max(0, total - (indep + assisted))
    state.independent_evidence_count = max(0, total - assisted)
    state.assisted_evidence_count = assisted
    state.is_mastered = p_known >= params.mastery_threshold


def evidence_event_from_backend_attempt(
    attempt: Dict[str, Any],
    concept_id: str,
    error_codes: Optional[List[str]] = None,
    error_categories: Optional[List[str]] = None,
    execution_result: Optional[Dict[str, Any]] = None,
    course_id: str = "web_mobile_app_dev",
) -> AssessmentEvidenceEvent:
    """
    Convert a backend `Attempt` (+ optional `ExecutionResult`) dict into an ML
    `AssessmentEvidenceEvent`.
    """
    score = attempt.get("score")
    partial_credit = None
    if isinstance(score, (int, float)) and not isinstance(score, bool):
        partial_credit = max(0.0, min(1.0, float(score) / 100.0 if score > 1.0 else float(score)))

    passed_tests = None
    failed_tests = None
    if execution_result:
        passed = execution_result.get("tests_passed")
        total = execution_result.get("total_tests")
        if isinstance(passed, int) and isinstance(total, int) and total >= passed >= 0:
            passed_tests = passed
            failed_tests = total - passed

    scaffolding_level = int(attempt.get("scaffolding_level_accessed", 0) or 0)
    was_assisted = bool(attempt.get("was_assisted", False)) or scaffolding_level > 0

    return AssessmentEvidenceEvent(
        evidence_id=str(attempt.get("id", f"attempt_{attempt.get('attempt_number', 1)}")),
        student_id=attempt["student_id"],
        course_id=course_id,
        assessment_id=attempt.get("assessment_id"),
        task_id=attempt.get("activity_id"),
        concept_id=concept_id,
        evidence_type=attempt.get("evidence_type", "practical"),
        is_correct=attempt.get("is_correct"),
        partial_credit=partial_credit,
        passed_test_cases=passed_tests,
        failed_test_cases=failed_tests,
        error_codes=list(error_codes or []),
        error_categories=list(error_categories or []),
        attempt_number=int(attempt.get("attempt_number", 1) or 1),
        was_assisted=was_assisted,
        hint_count=1 if was_assisted and scaffolding_level == 0 else scaffolding_level,
        is_reassessment=bool(attempt.get("is_reassessment", False)),
        is_delayed_retention=bool(attempt.get("is_delayed_retention", False)),
        time_spent_seconds=attempt.get("time_spent_seconds"),
        timestamp=attempt.get("completed_at") or attempt.get("started_at"),
    )


def summarize_diagnostics_for_backend(
    diagnostics: Iterable[ConceptDiagnosticOutput],
) -> Dict[str, Any]:
    """
    Create a backend-consumable summary payload from ML diagnostic outputs
    without collapsing per-concept evidence into a single score.
    """
    items = [d.model_dump(mode="json") for d in diagnostics]
    return {
        "concept_diagnostics": items,
        "concepts_evaluated": len(items),
        "concepts_requiring_attention": [
            d["concept_id"]
            for d in items
            if d["diagnosis_state"] in ("KNOWLEDGE_GAP", "RECURRING_ERROR", "POSSIBLE_MISCONCEPTION")
        ],
    }
