import pytest
from pydantic import ValidationError

from ml_models.feature_engineering import (
    extract_concept_features,
    validate_evidence_event,
)


def test_extract_concept_features_separates_conceptual_practical_and_assisted():
    events = [
        {
            "evidence_id": "ev_1",
            "student_id": 10,
            "task_id": "task_1",
            "concept_id": "html_forms",
            "evidence_type": "conceptual",
            "is_correct": True,
            "was_assisted": False,
            "partial_credit": 1.0,
            "time_spent_seconds": 300.0,
        },
        {
            "evidence_id": "ev_2",
            "student_id": 10,
            "task_id": "task_2",
            "concept_id": "html_forms",
            "evidence_type": "practical",
            "is_correct": False,
            "was_assisted": False,
            "partial_credit": 0.4,
            "passed_test_cases": 2,
            "failed_test_cases": 3,
            "error_codes": ["HTML_MISSING_LABEL"],
            "error_categories": ["html_accessibility_error"],
            "time_spent_seconds": 10.0,
        },
        {
            "evidence_id": "ev_3",
            "student_id": 10,
            "task_id": "task_3",
            "concept_id": "html_forms",
            "evidence_type": "practical",
            "is_correct": True,
            "was_assisted": True,
            "hint_count": 2,
            "partial_credit": 0.9,
            "passed_test_cases": 5,
            "failed_test_cases": 0,
        },
    ]

    features_map = extract_concept_features(events)
    feat = features_map["html_forms"]

    assert feat.total_events == 3
    assert feat.valid_evidenced_attempts == 3
    assert feat.distinct_tasks_count == 3
    assert feat.conceptual_attempts == 1
    assert feat.conceptual_correct_rate == 1.0
    assert feat.practical_attempts == 2
    assert feat.practical_correct_rate == 0.5
    assert feat.independent_attempts == 2
    assert feat.independent_correct_count == 1
    assert feat.independent_correct_rate == 0.5
    assert feat.assisted_attempts == 1
    assert feat.assisted_correct_count == 1
    assert feat.hint_exposed_attempts == 1
    assert feat.passed_tests_total == 7
    assert feat.failed_tests_total == 3
    assert feat.error_code_counts == {"HTML_MISSING_LABEL": 1}
    assert feat.supporting_evidence_ids == ["ev_1", "ev_2", "ev_3"]


def test_missing_evidence_is_never_treated_as_incorrect():
    events = [
        {
            "evidence_id": "ev_missing_1",
            "student_id": 1,
            "concept_id": "css_flexbox",
            "is_correct": None,
        },
        {
            "evidence_id": "ev_valid_1",
            "student_id": 1,
            "concept_id": "css_flexbox",
            "is_correct": True,
            "was_assisted": False,
        },
    ]

    feat = extract_concept_features(events)["css_flexbox"]
    assert feat.total_events == 2
    assert feat.missing_evidence_count == 1
    assert feat.valid_evidenced_attempts == 1
    assert feat.independent_correct_rate == 1.0


def test_completion_time_does_not_alter_ability_features():
    fast_events = [
        {
            "evidence_id": "ev_a",
            "student_id": 1,
            "concept_id": "dom_manipulation",
            "is_correct": True,
            "time_spent_seconds": 5.0,
        }
    ]
    slow_events = [
        {
            "evidence_id": "ev_a",
            "student_id": 1,
            "concept_id": "dom_manipulation",
            "is_correct": True,
            "time_spent_seconds": 1800.0,
        }
    ]
    assert extract_concept_features(fast_events) == extract_concept_features(slow_events)


def test_unknown_concept_id_rejected_unless_allowed():
    bad_event = {
        "evidence_id": "ev_1",
        "student_id": 1,
        "concept_id": "custom_extension_concept",
        "is_correct": True,
    }
    with pytest.raises(ValueError):
        validate_evidence_event(bad_event)

    accepted = validate_evidence_event(bad_event, allow_unknown_concepts=True)
    assert accepted.concept_id == "custom_extension_concept"


def test_invalid_payloads_rejected():
    with pytest.raises(TypeError):
        validate_evidence_event("not_a_dict")  # type: ignore[arg-type]

    with pytest.raises(ValidationError):
        validate_evidence_event(
            {
                "evidence_id": "",
                "student_id": 1,
                "concept_id": "html_forms",
            }
        )

    with pytest.raises(ValidationError):
        validate_evidence_event(
            {
                "evidence_id": "ev_bad_rubric",
                "student_id": 1,
                "concept_id": "html_forms",
                "rubric_scores": {"accessibility": 1.5},
            }
        )
