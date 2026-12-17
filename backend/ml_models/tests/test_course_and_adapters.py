from ml_models.adapters import (
    apply_backend_skill_snapshot,
    evidence_event_from_backend_attempt,
    skill_parameters_from_backend_dict,
    summarize_diagnostics_for_backend,
    to_backend_bkt_update_dict,
)
from ml_models.bkt import BayesianKnowledgeTracer
from ml_models.course_topics import (
    CourseConcept,
    CourseTaxonomy,
    MVP_CONCEPT_IDS,
    get_concept,
    list_mvp_concepts,
)
from ml_models.diagnostic_inference import diagnostic_inference_engine
from ml_models.topics import COURSE_TAXONOMY


def test_mvp_concepts_present_and_reexported():
    mvp = list_mvp_concepts()
    assert {c.concept_id for c in mvp} == set(MVP_CONCEPT_IDS)
    assert COURSE_TAXONOMY.is_valid("html_forms")
    assert get_concept("form_validation").module_number == 6


def test_taxonomy_extensible():
    taxonomy = CourseTaxonomy()
    taxonomy.register_concept(
        CourseConcept(
            concept_id="native_mobile_bridge",
            display_name="Native Mobile Extensions",
            module_number=13,
            module_name="Future Mobile Extension",
        )
    )
    assert taxonomy.is_valid("native_mobile_bridge")


def test_backend_adapters_roundtrip():
    params = skill_parameters_from_backend_dict(
        {
            "p_known": 0.30,
            "p_transit": 0.18,
            "p_guess": 0.12,
            "p_slip": 0.08,
        }
    )
    assert params.p_init == 0.30
    assert params.p_learn == 0.18

    tracer = BayesianKnowledgeTracer()
    apply_backend_skill_snapshot(
        tracer,
        {
            "student_id": 42,
            "concept_id": "html_forms",
            "p_known": 0.45,
            "p_learn": 0.18,
            "p_guess": 0.15,
            "p_slip": 0.08,
            "independent_success_count": 2,
            "assisted_success_count": 1,
            "total_attempts": 4,
        },
    )
    bkt_res = tracer.update_concept("html_forms", True, learner_id="42")
    backend_dict = to_backend_bkt_update_dict(bkt_res)
    assert backend_dict["skill_name"] == "html_forms"
    assert backend_dict["next_prior_p_known"] == bkt_res.updated_probability

    ev = evidence_event_from_backend_attempt(
        attempt={
            "id": 901,
            "student_id": 42,
            "activity_id": 55,
            "attempt_number": 1,
            "is_correct": False,
            "score": 40.0,
            "was_assisted": False,
            "scaffolding_level_accessed": 0,
        },
        concept_id="html_forms",
        error_codes=["HTML_MISSING_LABEL"],
        error_categories=["html_accessibility_error"],
        execution_result={"tests_passed": 2, "total_tests": 5},
    )
    assert ev.partial_credit == 0.4
    assert ev.passed_test_cases == 2
    assert ev.failed_test_cases == 3

    diags = diagnostic_inference_engine.diagnose_from_events(42, [ev])
    summary = summarize_diagnostics_for_backend(diags.values())
    assert summary["concepts_evaluated"] == 1
