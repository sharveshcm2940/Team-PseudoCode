import pytest

from ml_models.intervention import (
    InterventionSelector,
    InterventionType,
    LearningPriorityPlanner,
)
from ml_models.schemas import ConceptDiagnosticOutput, DiagnosisState, ReassessmentStatus


@pytest.fixture
def selector():
    return InterventionSelector()


@pytest.fixture
def planner():
    return LearningPriorityPlanner()


def test_low_mastery_selects_explanation(selector):
    result = selector.select(0.20)
    assert result.intervention == InterventionType.EXPLANATION
    assert result.priority == "high"


def test_medium_mastery_selects_worked_example(selector):
    result = selector.select(0.55)
    assert result.intervention == InterventionType.WORKED_EXAMPLE


def test_developing_mastery_selects_practice(selector):
    result = selector.select(0.75)
    assert result.intervention == InterventionType.PRACTICE


def test_high_mastery_selects_practice(selector):
    result = selector.select(0.95)
    assert result.intervention == InterventionType.PRACTICE
    assert result.priority == "low"


@pytest.mark.parametrize(
    "category,expected_type",
    [
        ("css_flexbox_error", InterventionType.VISUALIZATION),
        ("dom_manipulation_error", InterventionType.VISUALIZATION),
        ("javascript_scope_error", InterventionType.EXPLANATION),
        ("async_javascript_error", InterventionType.EXPLANATION),
        ("web_security_issue", InterventionType.EXPLANATION),
        ("html_accessibility_error", InterventionType.HINT),
        ("sql_syntax_error", InterventionType.HINT),
        ("logical_error", InterventionType.HINT),
    ],
)
def test_web_categories_map_cleanly(selector, category, expected_type):
    result = selector.select(0.60, error_category=category)
    assert result.intervention == expected_type


def test_repeated_errors_take_priority(selector):
    result = selector.select(0.20, error_category="html_syntax_error", repeated_errors=3)
    assert result.intervention == InterventionType.WORKED_EXAMPLE
    assert result.priority == "high"


def test_invalid_inputs_rejected(selector):
    with pytest.raises(ValueError):
        selector.select(1.5)
    with pytest.raises(TypeError):
        selector.select("0.75")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        selector.select(0.50, repeated_errors=-1)
    with pytest.raises(TypeError):
        selector.select(0.50, repeated_errors=1.5)  # type: ignore[arg-type]


def test_learning_priority_planner_orders_and_scopes_handoff(planner):
    diagnostics = [
        ConceptDiagnosticOutput(
            student_id=101,
            concept_id="html_forms",
            mastery_estimate=0.90,
            mastery_status="mastered",
            diagnosis_state=DiagnosisState.STRONG,
            confidence=0.88,
            evidence_count=4,
            supporting_evidence_ids=["e1", "e2", "e3", "e4"],
            reason="Strong mastery.",
            recommended_priority="none",
            reassessment_status=ReassessmentStatus.NOT_REASSESSED,
            model_version="2.0.0",
        ),
        ConceptDiagnosticOutput(
            student_id=101,
            concept_id="css_flexbox",
            mastery_estimate=0.30,
            mastery_status="in_progress",
            diagnosis_state=DiagnosisState.POSSIBLE_MISCONCEPTION,
            error_category="css_flexbox_error",
            confidence=0.80,
            evidence_count=3,
            supporting_evidence_ids=["e5", "e6", "e7"],
            reason="Repeated axis confusion across tasks.",
            recommended_priority="critical",
            reassessment_status=ReassessmentStatus.NOT_REASSESSED,
            model_version="2.0.0",
        ),
        ConceptDiagnosticOutput(
            student_id=101,
            concept_id="dom_manipulation",
            mastery_estimate=0.35,
            mastery_status="in_progress",
            diagnosis_state=DiagnosisState.KNOWLEDGE_GAP,
            confidence=0.72,
            evidence_count=3,
            supporting_evidence_ids=["e8", "e9", "e10"],
            reason="Low mastery and weak independent rate.",
            recommended_priority="high",
            reassessment_status=ReassessmentStatus.NOT_REASSESSED,
            model_version="2.0.0",
            prerequisite_gaps=["js_variables_functions"],
        ),
    ]

    recs = planner.recommend_priorities(diagnostics)
    assert [r.concept_id for r in recs] == ["css_flexbox", "dom_manipulation"]
    assert recs[0].priority == "critical"
    assert recs[0].reassessment_needed is True
    assert recs[0].supporting_evidence_ids == ["e5", "e6", "e7"]
    assert "css_flexbox_error" in recs[0].suggested_learning_focus
    assert "js_variables_functions" in recs[1].suggested_learning_focus
