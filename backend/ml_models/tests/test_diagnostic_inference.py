import pytest

from ml_models.bkt import BayesianKnowledgeTracer, SkillParameters
from ml_models.diagnostic_inference import DiagnosticInferenceEngine
from ml_models.feature_engineering import extract_concept_features
from ml_models.schemas import DiagnosisState, ReassessmentStatus


@pytest.fixture
def engine():
    return DiagnosticInferenceEngine()


def test_diagnose_insufficient_evidence(engine):
    events = [
        {
            "evidence_id": "e1",
            "student_id": "stu_1",
            "concept_id": "html_forms",
            "is_correct": True,
        }
    ]
    out = engine.diagnose_from_events("stu_1", events)["html_forms"]
    assert out.diagnosis_state == DiagnosisState.INSUFFICIENT_EVIDENCE
    assert out.evidence_count == 1
    assert out.confidence <= 0.35
    assert out.supporting_evidence_ids == ["e1"]


def test_diagnose_strong_requires_independent_mastery(engine):
    tracer = BayesianKnowledgeTracer(
        {"html_forms": SkillParameters(p_init=0.70, p_learn=0.25, p_guess=0.10, p_slip=0.05)}
    )
    events = [
        {
            "evidence_id": f"e{i}",
            "student_id": "stu_2",
            "task_id": f"task_{i}",
            "concept_id": "html_forms",
            "is_correct": True,
            "was_assisted": False,
        }
        for i in range(1, 5)
    ]
    out = engine.diagnose_from_events("stu_2", events, tracer=tracer)["html_forms"]
    assert out.diagnosis_state == DiagnosisState.STRONG
    assert out.mastery_status == "mastered"
    assert out.raw_independent_score == 1.0
    assert out.mastery_estimate >= 0.85


def test_assisted_only_success_is_developing_not_strong(engine):
    tracer = BayesianKnowledgeTracer(
        {"css_flexbox": SkillParameters(p_init=0.88, p_learn=0.15, p_guess=0.10, p_slip=0.10)}
    )
    events = [
        {
            "evidence_id": f"e{i}",
            "student_id": "stu_3",
            "task_id": f"task_{i}",
            "concept_id": "css_flexbox",
            "is_correct": True,
            "was_assisted": True,
            "hint_count": 2,
        }
        for i in range(1, 4)
    ]
    out = engine.diagnose_from_events("stu_3", events, tracer=tracer)["css_flexbox"]
    assert out.diagnosis_state == DiagnosisState.DEVELOPING
    assert out.mastery_status != "mastered"
    assert "Assisted success" in out.reason


def test_diagnose_developing_mixed_independent_performance(engine):
    events = [
        {"evidence_id": "e1", "student_id": "s", "task_id": "t1", "concept_id": "js_variables_functions", "is_correct": False},
        {"evidence_id": "e2", "student_id": "s", "task_id": "t2", "concept_id": "js_variables_functions", "is_correct": True},
        {"evidence_id": "e3", "student_id": "s", "task_id": "t3", "concept_id": "js_variables_functions", "is_correct": True},
        {"evidence_id": "e4", "student_id": "s", "task_id": "t4", "concept_id": "js_variables_functions", "is_correct": True},
    ]
    out = engine.diagnose_from_events("s", events)["js_variables_functions"]
    assert out.diagnosis_state in (DiagnosisState.DEVELOPING, DiagnosisState.STRONG)
    assert out.diagnosis_state != DiagnosisState.KNOWLEDGE_GAP


def test_diagnose_knowledge_gap_with_prerequisite_gap(engine):
    events = [
        {"evidence_id": "e1", "student_id": "s", "task_id": "t1", "concept_id": "js_variables_functions", "is_correct": False},
        {"evidence_id": "e2", "student_id": "s", "task_id": "t2", "concept_id": "js_variables_functions", "is_correct": False},
        {"evidence_id": "e3", "student_id": "s", "task_id": "t3", "concept_id": "dom_manipulation", "is_correct": False},
        {"evidence_id": "e4", "student_id": "s", "task_id": "t4", "concept_id": "dom_manipulation", "is_correct": False},
    ]
    results = engine.diagnose_from_events("s", events)
    assert results["js_variables_functions"].diagnosis_state == DiagnosisState.KNOWLEDGE_GAP
    assert results["dom_manipulation"].diagnosis_state == DiagnosisState.KNOWLEDGE_GAP
    assert "js_variables_functions" in results["dom_manipulation"].prerequisite_gaps


def test_diagnose_recurring_error_same_task(engine):
    events = [
        {
            "evidence_id": "e1",
            "student_id": "s",
            "task_id": "same_task",
            "concept_id": "event_handling",
            "is_correct": False,
            "error_codes": ["EVENT_PREVENT_DEFAULT"],
            "error_categories": ["event_handling_error"],
        },
        {
            "evidence_id": "e2",
            "student_id": "s",
            "task_id": "same_task",
            "concept_id": "event_handling",
            "is_correct": False,
            "error_codes": ["EVENT_PREVENT_DEFAULT"],
            "error_categories": ["event_handling_error"],
        },
    ]
    out = engine.diagnose_from_events("s", events)["event_handling"]
    assert out.diagnosis_state == DiagnosisState.RECURRING_ERROR
    assert out.error_category == "event_handling_error"
    assert out.supporting_evidence_ids == ["e1", "e2"]


def test_diagnose_possible_misconception_across_distinct_tasks(engine):
    events = [
        {
            "evidence_id": "e1",
            "student_id": "s",
            "task_id": "task_1",
            "concept_id": "css_flexbox",
            "is_correct": False,
            "error_codes": ["CSS_FLEXBOX_AXIS"],
            "error_categories": ["css_flexbox_error"],
        },
        {
            "evidence_id": "e2",
            "student_id": "s",
            "task_id": "task_2",
            "concept_id": "css_flexbox",
            "is_correct": False,
            "error_codes": ["CSS_FLEXBOX_AXIS"],
            "error_categories": ["css_flexbox_error"],
        },
    ]
    out = engine.diagnose_from_events("s", events)["css_flexbox"]
    assert out.diagnosis_state == DiagnosisState.POSSIBLE_MISCONCEPTION
    assert out.recommended_priority == "critical"
    assert out.supporting_evidence_ids == ["e1", "e2"]


def test_reassessment_single_correct_attempt_not_mastered(engine):
    before_events = [
        {
            "evidence_id": "b1",
            "student_id": "s",
            "task_id": "t1",
            "concept_id": "form_validation",
            "is_correct": False,
            "error_codes": ["FORM_VALIDATION_ERROR"],
            "error_categories": ["form_validation_error"],
        },
        {
            "evidence_id": "b2",
            "student_id": "s",
            "task_id": "t2",
            "concept_id": "form_validation",
            "is_correct": False,
            "error_codes": ["FORM_VALIDATION_ERROR"],
            "error_categories": ["form_validation_error"],
        },
    ]
    after_events = before_events + [
        {
            "evidence_id": "r1",
            "student_id": "s",
            "task_id": "t3",
            "concept_id": "form_validation",
            "is_correct": True,
            "is_reassessment": True,
        }
    ]
    before_feat = extract_concept_features(before_events)["form_validation"]
    after_feat = extract_concept_features(after_events)["form_validation"]
    before_out = engine.diagnose_from_events("s", before_events)["form_validation"]
    after_out = engine.diagnose_from_events("s", after_events)["form_validation"]

    cmp = engine.compare_reassessment(before_out, before_feat, after_out, after_feat)
    assert cmp.insufficient_followup_evidence is True
    assert cmp.mastered_after_reassessment is False
    assert cmp.reassessment_status == ReassessmentStatus.INSUFFICIENT_FOLLOWUP


def test_reassessment_resolves_misconception_after_repeated_independent_success(engine):
    before_events = [
        {
            "evidence_id": "b1",
            "student_id": "s",
            "task_id": "t1",
            "concept_id": "css_flexbox",
            "is_correct": False,
            "error_codes": ["CSS_FLEXBOX_AXIS"],
            "error_categories": ["css_flexbox_error"],
        },
        {
            "evidence_id": "b2",
            "student_id": "s",
            "task_id": "t2",
            "concept_id": "css_flexbox",
            "is_correct": False,
            "error_codes": ["CSS_FLEXBOX_AXIS"],
            "error_categories": ["css_flexbox_error"],
        },
    ]
    followup_events = [
        {
            "evidence_id": "r1",
            "student_id": "s",
            "task_id": "t3",
            "concept_id": "css_flexbox",
            "is_correct": True,
            "is_reassessment": True,
        },
        {
            "evidence_id": "r2",
            "student_id": "s",
            "task_id": "t4",
            "concept_id": "css_flexbox",
            "is_correct": True,
            "is_reassessment": True,
        },
        {
            "evidence_id": "r3",
            "student_id": "s",
            "task_id": "t5",
            "concept_id": "css_flexbox",
            "is_correct": True,
            "is_reassessment": True,
        },
    ]
    after_events = before_events + followup_events

    before_feat = extract_concept_features(before_events)["css_flexbox"]
    after_feat = extract_concept_features(after_events)["css_flexbox"]
    before_out = engine.diagnose_from_events("s", before_events)["css_flexbox"]
    after_out = engine.diagnose_from_events("s", after_events)["css_flexbox"]

    from ml_models.feature_engineering import validate_evidence_stream
    validated_followup = validate_evidence_stream(followup_events)

    cmp = engine.compare_reassessment(
        before_out,
        before_feat,
        after_out,
        after_feat,
        followup_events=validated_followup,
    )
    assert cmp.improved_performance is True
    assert cmp.misconception_status == "resolved"
    assert cmp.reassessment_status == ReassessmentStatus.MISCONCEPTION_RESOLVED
    assert cmp.resolved_recurring_errors == ["CSS_FLEXBOX_AXIS"]
    assert cmp.insufficient_followup_evidence is False


def test_reassessment_persistent_gap_when_errors_continue(engine):
    before_events = [
        {"evidence_id": "b1", "student_id": "s", "task_id": "t1", "concept_id": "dom_manipulation", "is_correct": False, "error_codes": ["DOM_SELECTOR_ERROR"]},
        {"evidence_id": "b2", "student_id": "s", "task_id": "t2", "concept_id": "dom_manipulation", "is_correct": False, "error_codes": ["DOM_SELECTOR_ERROR"]},
    ]
    followup_events = [
        {"evidence_id": "r1", "student_id": "s", "task_id": "t3", "concept_id": "dom_manipulation", "is_correct": False, "is_reassessment": True, "error_codes": ["DOM_SELECTOR_ERROR"]},
        {"evidence_id": "r2", "student_id": "s", "task_id": "t4", "concept_id": "dom_manipulation", "is_correct": False, "is_reassessment": True, "error_codes": ["DOM_SELECTOR_ERROR"]},
    ]
    after_events = before_events + followup_events

    before_feat = extract_concept_features(before_events)["dom_manipulation"]
    after_feat = extract_concept_features(after_events)["dom_manipulation"]
    before_out = engine.diagnose_from_events("s", before_events)["dom_manipulation"]
    after_out = engine.diagnose_from_events("s", after_events)["dom_manipulation"]

    from ml_models.feature_engineering import validate_evidence_stream
    cmp = engine.compare_reassessment(
        before_out,
        before_feat,
        after_out,
        after_feat,
        followup_events=validate_evidence_stream(followup_events),
    )
    assert cmp.improved_performance is False
    assert cmp.persistent_knowledge_gap is True
    assert cmp.misconception_status == "confirmed"
    assert cmp.reassessment_status == ReassessmentStatus.MISCONCEPTION_CONFIRMED
