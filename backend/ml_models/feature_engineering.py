"""
Feature Engineering and Evidence Aggregation for Web & Mobile Application Development.

Transforms structured assessment events into concept-linked diagnostic features
while enforcing core pedagogical invariants:
1. Conceptual and practical evidence remain separate.
2. Assisted success is tracked separately from independent performance.
3. Completion time is NEVER used as a direct measure of ability.
4. Missing/ungraded evidence (`is_correct=None`) is NEVER treated as incorrect.
5. Every aggregated feature set preserves provenance (`supporting_evidence_ids`).
"""

from collections import defaultdict
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Union

from ml_models.course_topics import COURSE_TAXONOMY
from ml_models.schemas import AssessmentEvidenceEvent, ConceptFeatures


def validate_evidence_event(
    raw_event: Union[AssessmentEvidenceEvent, Dict[str, Any]],
    known_concepts: Optional[Set[str]] = None,
    allow_unknown_concepts: bool = False,
) -> AssessmentEvidenceEvent:
    """
    Validate and normalize a raw assessment event payload into an
    `AssessmentEvidenceEvent`. Rejects malformed payloads and unknown concept IDs
    unless `allow_unknown_concepts=True`.
    """
    if isinstance(raw_event, AssessmentEvidenceEvent):
        event = raw_event
    elif isinstance(raw_event, dict):
        event = AssessmentEvidenceEvent.model_validate(raw_event)
    else:
        raise TypeError(
            "Evidence event must be an AssessmentEvidenceEvent or dict"
        )

    if not allow_unknown_concepts:
        if known_concepts is not None:
            if event.concept_id not in known_concepts:
                raise ValueError(f"Unknown concept_id: {event.concept_id}")
        elif not COURSE_TAXONOMY.is_valid(event.concept_id):
            raise ValueError(f"Unknown concept_id: {event.concept_id}")

    return event


def validate_evidence_stream(
    events: Sequence[Union[AssessmentEvidenceEvent, Dict[str, Any]]],
    known_concepts: Optional[Set[str]] = None,
    allow_unknown_concepts: bool = False,
) -> List[AssessmentEvidenceEvent]:
    """Validate a sequence of evidence events."""
    if not isinstance(events, (list, tuple)):
        raise TypeError("events must be a list or tuple of evidence events")

    return [
        validate_evidence_event(
            item,
            known_concepts=known_concepts,
            allow_unknown_concepts=allow_unknown_concepts,
        )
        for item in events
    ]


def _compute_recent_trend(ordered_outcomes: List[bool]) -> str:
    """
    Compute simple explainable trend from ordered boolean outcomes.
    Requires at least 3 valid outcomes to establish a directional trend.
    """
    if len(ordered_outcomes) < 3:
        return "insufficient"

    midpoint = len(ordered_outcomes) // 2
    earlier = ordered_outcomes[:midpoint]
    later = ordered_outcomes[midpoint:]

    earlier_rate = sum(1 for x in earlier if x) / len(earlier)
    later_rate = sum(1 for x in later if x) / len(later)
    delta = later_rate - earlier_rate

    if delta >= 0.20:
        return "improving"
    if delta <= -0.20:
        return "declining"
    return "stable"


def aggregate_concept_features(
    concept_id: str,
    events: Sequence[AssessmentEvidenceEvent],
) -> ConceptFeatures:
    """
    Aggregate validated evidence events belonging to a single concept.
    """
    concept_events = [e for e in events if e.concept_id == concept_id]
    # Order chronologically when timestamps exist, otherwise preserve attempt_number/order
    ordered = sorted(
        enumerate(concept_events),
        key=lambda pair: (
            pair[1].timestamp is not None,
            pair[1].timestamp.isoformat() if pair[1].timestamp else "",
            pair[1].attempt_number,
            pair[0],
        ),
    )
    sorted_events = [pair[1] for pair in ordered]

    valid_attempts = 0
    missing_count = 0
    tasks: Set[str] = set()

    conceptual_attempts = 0
    conceptual_correct = 0
    practical_attempts = 0
    practical_correct = 0

    independent_attempts = 0
    independent_correct = 0
    assisted_attempts = 0
    assisted_correct = 0
    hint_exposed_attempts = 0

    partial_credits: List[float] = []
    passed_tests_total = 0
    failed_tests_total = 0

    error_code_counts: Dict[str, int] = defaultdict(int)
    error_task_sets: Dict[str, Set[str]] = defaultdict(set)
    error_category_counts: Dict[str, int] = defaultdict(int)

    reassessment_attempts = 0
    reassessment_independent_correct = 0
    delayed_retention_attempts = 0
    delayed_retention_correct = 0

    ordered_valid_outcomes: List[bool] = []
    supporting_evidence_ids: List[str] = []

    for idx, ev in enumerate(sorted_events):
        supporting_evidence_ids.append(ev.evidence_id)
        task_key = str(ev.task_id) if ev.task_id is not None else f"__event_{ev.evidence_id}"
        tasks.add(task_key)

        if ev.hint_count > 0 or ev.was_assisted:
            hint_exposed_attempts += 1

        if ev.partial_credit is not None:
            partial_credits.append(float(ev.partial_credit))

        if ev.passed_test_cases is not None:
            passed_tests_total += ev.passed_test_cases
        if ev.failed_test_cases is not None:
            failed_tests_total += ev.failed_test_cases

        for code in ev.error_codes:
            if isinstance(code, str) and code.strip():
                clean_code = code.strip()
                error_code_counts[clean_code] += 1
                error_task_sets[clean_code].add(task_key)

        for cat in ev.error_categories:
            if isinstance(cat, str) and cat.strip():
                error_category_counts[cat.strip()] += 1

        # Missing correctness must NEVER be treated as incorrect
        if ev.is_correct is None:
            missing_count += 1
            continue

        valid_attempts += 1
        ordered_valid_outcomes.append(ev.is_correct)

        if ev.evidence_type == "conceptual":
            conceptual_attempts += 1
            if ev.is_correct:
                conceptual_correct += 1
        else:
            practical_attempts += 1
            if ev.is_correct:
                practical_correct += 1

        if ev.was_assisted:
            assisted_attempts += 1
            if ev.is_correct:
                assisted_correct += 1
        else:
            independent_attempts += 1
            if ev.is_correct:
                independent_correct += 1

        if ev.is_reassessment:
            reassessment_attempts += 1
            if ev.is_correct and not ev.was_assisted:
                reassessment_independent_correct += 1

        if ev.is_delayed_retention:
            delayed_retention_attempts += 1
            if ev.is_correct:
                delayed_retention_correct += 1

    recurring_error_codes = sorted(
        code for code, count in error_code_counts.items() if count >= 2
    )

    return ConceptFeatures(
        concept_id=concept_id,
        total_events=len(sorted_events),
        valid_evidenced_attempts=valid_attempts,
        missing_evidence_count=missing_count,
        distinct_tasks_count=len(tasks),
        conceptual_attempts=conceptual_attempts,
        conceptual_correct_rate=(
            round(conceptual_correct / conceptual_attempts, 4)
            if conceptual_attempts > 0
            else None
        ),
        practical_attempts=practical_attempts,
        practical_correct_rate=(
            round(practical_correct / practical_attempts, 4)
            if practical_attempts > 0
            else None
        ),
        independent_attempts=independent_attempts,
        independent_correct_count=independent_correct,
        independent_correct_rate=(
            round(independent_correct / independent_attempts, 4)
            if independent_attempts > 0
            else None
        ),
        assisted_attempts=assisted_attempts,
        assisted_correct_count=assisted_correct,
        hint_exposed_attempts=hint_exposed_attempts,
        mean_partial_credit=(
            round(sum(partial_credits) / len(partial_credits), 4)
            if partial_credits
            else None
        ),
        passed_tests_total=passed_tests_total,
        failed_tests_total=failed_tests_total,
        error_code_counts=dict(error_code_counts),
        error_distinct_task_counts={
            code: len(task_set) for code, task_set in error_task_sets.items()
        },
        recurring_error_codes=recurring_error_codes,
        error_category_counts=dict(error_category_counts),
        reassessment_attempts=reassessment_attempts,
        reassessment_independent_correct=reassessment_independent_correct,
        delayed_retention_attempts=delayed_retention_attempts,
        delayed_retention_correct=delayed_retention_correct,
        recent_trend=_compute_recent_trend(ordered_valid_outcomes),
        supporting_evidence_ids=supporting_evidence_ids,
    )


def extract_concept_features(
    events: Sequence[Union[AssessmentEvidenceEvent, Dict[str, Any]]],
    known_concepts: Optional[Set[str]] = None,
    allow_unknown_concepts: bool = False,
) -> Dict[str, ConceptFeatures]:
    """
    Validate raw assessment events and return concept-linked aggregated features
    keyed by `concept_id`.
    """
    validated = validate_evidence_stream(
        events,
        known_concepts=known_concepts,
        allow_unknown_concepts=allow_unknown_concepts,
    )
    concept_ids = sorted({ev.concept_id for ev in validated})
    return {
        cid: aggregate_concept_features(cid, validated)
        for cid in concept_ids
    }


def extract_single_concept_features(
    concept_id: str,
    events: Sequence[Union[AssessmentEvidenceEvent, Dict[str, Any]]],
    allow_unknown_concepts: bool = False,
) -> ConceptFeatures:
    """Convenience helper to extract features for a single specified concept."""
    if not allow_unknown_concepts and not COURSE_TAXONOMY.is_valid(concept_id):
        raise ValueError(f"Unknown concept_id: {concept_id}")
    validated = validate_evidence_stream(
        events,
        allow_unknown_concepts=allow_unknown_concepts,
    )
    return aggregate_concept_features(concept_id, validated)


__all__ = [
    "aggregate_concept_features",
    "extract_concept_features",
    "extract_single_concept_features",
    "validate_evidence_event",
    "validate_evidence_stream",
]
