import math
import pytest

from ml_models.bkt import (
    BKTResult,
    BayesianKnowledgeTracer,
    MVP_CONCEPT_IDS,
    SkillParameters,
)


@pytest.fixture
def bkt():
    return BayesianKnowledgeTracer()


def test_mvp_concepts_configured(bkt):
    """All six Web & Mobile MVP concepts should be initialized with distinct priors."""
    all_mastery = bkt.get_all_mastery()
    for concept_id in MVP_CONCEPT_IDS:
        assert concept_id in all_mastery
        assert 0.0 <= all_mastery[concept_id] <= 1.0


def test_initial_mastery_varies_by_concept(bkt):
    """Concepts can have distinct configured initial probabilities."""
    assert bkt.get_mastery("html_forms") == 0.25
    assert bkt.get_mastery("dom_manipulation") == 0.18


def test_correct_answer_increases_mastery(bkt):
    previous = bkt.get_mastery("html_forms")
    result = bkt.update_concept("html_forms", True)

    assert isinstance(result, BKTResult)
    assert result.updated_probability > previous
    assert result.is_correct is True
    assert result.evidence_count == 1
    assert result.correct_count == 1
    assert result.incorrect_count == 0
    assert result.is_calibrated is False


def test_incorrect_answer_decreases_posterior(bkt):
    previous = bkt.get_mastery("css_flexbox")
    result = bkt.update_concept("css_flexbox", False)

    assert result.posterior_probability < previous
    assert result.is_correct is False
    assert result.incorrect_count == 1


def test_mastery_estimate_distinct_from_raw_accuracy(bkt):
    """BKT latent mastery must remain distinct from raw percentage accuracy."""
    result = bkt.update_concept("js_variables_functions", True)
    assert result.raw_accuracy == 1.0
    assert result.estimated_mastery < 1.0
    assert result.mastery_status == "in_progress"


def test_probability_bounds_and_numerical_edge_cases():
    """Extreme parameter values (0.0 / 1.0) must not crash or exceed [0, 1]."""
    params = {
        "html_forms": SkillParameters(
            p_init=0.0,
            p_learn=0.0,
            p_guess=0.0,
            p_slip=0.0,
            mastery_threshold=0.85,
        ),
        "css_flexbox": SkillParameters(
            p_init=1.0,
            p_learn=1.0,
            p_guess=1.0,
            p_slip=1.0,
            mastery_threshold=0.85,
        ),
    }
    engine = BayesianKnowledgeTracer(params)

    res_impossible = engine.update_concept("html_forms", True)
    assert 0.0 <= res_impossible.posterior_probability <= 1.0
    assert 0.0 <= res_impossible.updated_probability <= 1.0

    res_edge = engine.update_concept("css_flexbox", False)
    assert 0.0 <= res_edge.posterior_probability <= 1.0
    assert 0.0 <= res_edge.updated_probability <= 1.0


def test_mastery_threshold_detection():
    parameters = {
        "dom_manipulation": SkillParameters(
            p_init=0.92,
            p_learn=0.10,
            p_guess=0.15,
            p_slip=0.10,
            mastery_threshold=0.85,
        )
    }
    engine = BayesianKnowledgeTracer(parameters)
    result = engine.update_concept("dom_manipulation", True)
    assert result.is_mastered is True
    assert result.mastery_status == "mastered"


def test_independent_concept_and_learner_states(bkt):
    """Updating one concept or learner must not alter others."""
    initial_events = bkt.get_mastery("event_handling")
    bkt.update_concept("html_forms", True, learner_id="student_a")

    assert bkt.get_mastery("event_handling", learner_id="student_a") == initial_events
    assert bkt.get_mastery("html_forms", learner_id="student_b") == 0.25


def test_sequential_update_behavior(bkt):
    r1 = bkt.update_concept("form_validation", True)
    r2 = bkt.update_concept("form_validation", True)
    r3 = bkt.update_concept("form_validation", True)

    assert r1.updated_probability < r2.updated_probability < r3.updated_probability
    assert r3.evidence_count == 3


def test_batch_and_multi_concept_updates(bkt):
    batch_results = bkt.update_batch("css_flexbox", [True, False, True, True])
    assert len(batch_results) == 4
    assert batch_results[-1].evidence_count == 4
    assert batch_results[-1].correct_count == 3
    assert batch_results[-1].incorrect_count == 1

    multi_results = bkt.update_multi_concept(
        {"html_forms": True, "event_handling": False}
    )
    assert set(multi_results.keys()) == {"html_forms", "event_handling"}
    assert multi_results["html_forms"].is_correct is True
    assert multi_results["event_handling"].is_correct is False


def test_reset_and_serialization(bkt):
    bkt.update_concept("html_forms", True, learner_id="learner_1")
    bkt.update_concept("css_flexbox", False, learner_id="learner_1")

    payload = bkt.to_dict()
    restored = BayesianKnowledgeTracer.from_dict(payload)
    assert restored.get_mastery("html_forms", learner_id="learner_1") == pytest.approx(
        bkt.get_mastery("html_forms", learner_id="learner_1")
    )

    result_dict = restored.update_concept("html_forms", True, learner_id="learner_1").to_dict()
    assert result_dict["concept_id"] == "html_forms"
    assert "estimated_mastery" in result_dict
    assert "raw_accuracy" in result_dict

    restored.reset_concept("html_forms", learner_id="learner_1")
    assert restored.get_mastery("html_forms", learner_id="learner_1") == 0.25

    restored.reset_all(learner_id="learner_1")
    assert restored.get_mastery("css_flexbox", learner_id="learner_1") == 0.20


def test_unknown_concept_handling():
    strict_bkt = BayesianKnowledgeTracer()
    with pytest.raises(ValueError):
        strict_bkt.update_concept("unknown_web_concept", True)

    permissive_bkt = BayesianKnowledgeTracer(allow_unknown_concepts=True)
    res = permissive_bkt.update_concept("custom_web_topic", True)
    assert res.concept_id == "custom_web_topic"
    assert res.evidence_count == 1


@pytest.mark.parametrize(
    "kwargs",
    [
        {"p_init": 1.5},
        {"p_learn": -0.1},
        {"p_guess": float("nan")},
        {"p_slip": float("inf")},
        {"mastery_threshold": 0.3},
    ],
)
def test_invalid_parameter_values(kwargs):
    with pytest.raises(ValueError):
        SkillParameters(**kwargs)


def test_invalid_parameter_and_answer_types(bkt):
    with pytest.raises(TypeError):
        SkillParameters(p_init=True)  # type: ignore[arg-type]

    with pytest.raises(TypeError):
        bkt.update_concept("html_forms", "correct")  # type: ignore[arg-type]
