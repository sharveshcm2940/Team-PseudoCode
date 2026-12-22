"""
Comprehensive Unit Test Suite for the Web & Mobile Learning Intelligence Engine.
Tests backend adapters delegating to `ml_models`:
1. Bayesian Knowledge Tracing (6 Web & Mobile MVP concepts)
2. Practical Error Classification (HTML, CSS, JS, DOM, Events, SQL, Security)
3. Cognitive Misconception Diagnosis (Candidate vs Confirmed thresholding)
4. 6-Level Progressive Scaffolding (L0 to L5)
5. Adaptive Intervention Selection
6. Learner State Management (Decoupled from LLMs)
7. Intervention Outcome Logging & Bandit Reward Signals
"""

from app.intelligence.bkt import BayesianKnowledgeTracer, SkillType, bkt_engine
from app.intelligence.error_classifier import ErrorCategory, ErrorSeverity, error_classifier
from app.intelligence.intervention import intervention_selector
from app.intelligence.misconceptions import (
    MisconceptionRecord,
    MisconceptionStatus,
    misconception_diagnoser,
)
from app.intelligence.outcome_logger import InterventionLifecycleRecord, outcome_logger
from app.intelligence.scaffolding import ScaffoldingLevel, scaffolding_engine
from app.intelligence.state_manager import learner_state_manager


# ==============================================================================
# 1. BAYESIAN KNOWLEDGE TRACING (BKT) TESTS
# ==============================================================================

def test_bkt_all_six_mvp_concepts_registered():
    """Verify all 6 Web & Mobile MVP concepts exist with valid parameters."""
    skills = [
        SkillType.HTML_FORMS,
        SkillType.CSS_FLEXBOX,
        SkillType.JS_VARIABLES_FUNCTIONS,
        SkillType.DOM_MANIPULATION,
        SkillType.EVENT_HANDLING,
        SkillType.FORM_VALIDATION,
    ]
    for s in skills:
        params = bkt_engine.get_skill_params(s)
        assert 0.0 < params.p_init < 1.0
        assert 0.0 < params.p_transit < 1.0
        assert 0.0 < params.p_guess < 1.0
        assert 0.0 < params.p_slip < 1.0
        assert params.mastery_threshold >= 0.85


def test_bkt_correct_answer_updates():
    tracer = BayesianKnowledgeTracer()
    prior = 0.25
    result = tracer.update_skill(SkillType.HTML_FORMS, prior, is_correct=True)

    assert result.next_prior_p_known > prior
    assert result.posterior_p_known > prior
    assert 0.0 <= result.next_prior_p_known <= 1.0
    assert result.is_correct is True


def test_bkt_incorrect_answer_updates():
    tracer = BayesianKnowledgeTracer()
    prior = 0.60
    result = tracer.update_skill(SkillType.CSS_FLEXBOX, prior, is_correct=False)

    assert result.posterior_p_known < prior
    assert result.is_correct is False


def test_bkt_multi_skill_independence():
    tracer = BayesianKnowledgeTracer()
    current_skills = {
        SkillType.HTML_FORMS: 0.25,
        SkillType.CSS_FLEXBOX: 0.20,
    }
    evidence = {
        SkillType.HTML_FORMS: True,
        SkillType.CSS_FLEXBOX: False,
    }
    updates = tracer.update_multi_skill(current_skills, evidence)

    assert updates[SkillType.HTML_FORMS.value].next_prior_p_known > 0.25
    assert updates[SkillType.CSS_FLEXBOX.value].posterior_p_known < 0.20


# ==============================================================================
# 2. PRACTICAL ERROR CLASSIFICATION TESTS
# ==============================================================================

def test_classify_html_missing_label():
    failures = [{"input": "<input id='email'>", "error": "Missing form label for email input"}]
    errors = error_classifier.classify_execution(
        code="<form><input id='email' name='email'></form>",
        test_failures=failures,
        technology="html",
    )
    categories = [e.category for e in errors]
    assert ErrorCategory.HTML_ACCESSIBILITY in categories


def test_classify_css_flexbox_axis():
    failures = [{"input": ".nav", "error": "Flexbox main-axis vs cross-axis confusion"}]
    errors = error_classifier.classify_execution(
        code=".nav { display: flex; }",
        test_failures=failures,
        technology="css",
    )
    categories = [e.category for e in errors]
    assert ErrorCategory.CSS_FLEXBOX in categories


def test_classify_js_syntax_error():
    errors = error_classifier.classify_execution(
        code="function test() {",
        stderr="SyntaxError: Unexpected end of input",
        technology="javascript",
    )
    assert len(errors) >= 1
    assert errors[0].category == ErrorCategory.JS_SYNTAX
    assert errors[0].severity == ErrorSeverity.CRITICAL


# ==============================================================================
# 3. MISCONCEPTION ACCUMULATION & INVARIANT TESTS
# ==============================================================================

def test_single_error_is_never_confirmed_misconception():
    """A single error MUST remain a Candidate, never Confirmed."""
    failures = [{"input": ".nav", "error": "Flexbox main-axis vs cross-axis confusion"}]
    errors = error_classifier.classify_execution(code=".nav {}", test_failures=failures, technology="css")

    history = misconception_diagnoser.evaluate_errors(classified_errors=errors)
    record = history.get("CSS_FLEXBOX_AXIS")

    assert record is not None
    assert record.observation_count == 1
    assert record.status == MisconceptionStatus.CANDIDATE


def test_repeated_error_promotes_to_confirmed_misconception():
    """When an error repeats across attempts (count >= 2), it is promoted to Confirmed."""
    failures = [{"input": ".nav", "error": "Flexbox main-axis vs cross-axis confusion"}]
    errors = error_classifier.classify_execution(code=".nav {}", test_failures=failures, technology="css")

    history = misconception_diagnoser.evaluate_errors(classified_errors=errors)
    assert history["CSS_FLEXBOX_AXIS"].status == MisconceptionStatus.CANDIDATE

    history = misconception_diagnoser.evaluate_errors(classified_errors=errors, existing_history=history)
    record = history["CSS_FLEXBOX_AXIS"]
    assert record.observation_count == 2
    assert record.status == MisconceptionStatus.CONFIRMED


# ==============================================================================
# 4. SIX-LEVEL PROGRESSIVE SCAFFOLDING TESTS (L0 to L5)
# ==============================================================================

def test_six_levels_of_scaffolding():
    levels = [
        (ScaffoldingLevel.L0_INDEPENDENT, "L0", True),
        (ScaffoldingLevel.L1_CONCEPTUAL_PROMPT, "L1", False),
        (ScaffoldingLevel.L2_TARGETED_HINT, "L2", False),
        (ScaffoldingLevel.L3_ALGORITHM_GUIDE, "L3", False),
        (ScaffoldingLevel.L4_PARTIAL_IMPL, "L4", False),
        (ScaffoldingLevel.L5_WORKED_SOLUTION, "L5", False),
    ]

    for lvl, tag, is_indep in levels:
        scaffold = scaffolding_engine.get_scaffolding(lvl)
        assert scaffold.level == lvl.value
        assert tag in scaffold.level_name
        assert len(scaffold.prompt_text) > 20
        assert scaffold.is_independent == is_indep

        if lvl == ScaffoldingLevel.L3_ALGORITHM_GUIDE:
            assert scaffold.pseudocode is not None

        if lvl in (ScaffoldingLevel.L4_PARTIAL_IMPL, ScaffoldingLevel.L5_WORKED_SOLUTION):
            assert scaffold.code_template is not None
            assert "<form" in scaffold.code_template


# ==============================================================================
# 5. ADAPTIVE INTERVENTION SELECTION TESTS
# ==============================================================================

def test_intervention_preserves_initial_independent_attempt():
    decision = intervention_selector.select_intervention(
        skill_mastery={"html_forms": 0.25},
        misconception_history={},
        activity_attempt_count=1,
        current_scaffolding_level=0,
        independent_success_ratio=0.5,
        target_concept_id="html_forms",
    )
    assert decision.selected_level == ScaffoldingLevel.L0_INDEPENDENT
    assert "unassisted" in decision.decision_rationale.lower()


def test_intervention_escalates_on_persistent_confirmed_misconception():
    confirmed_misc = {
        "CSS_FLEXBOX_AXIS": MisconceptionRecord(
            rule_code="CSS_FLEXBOX_AXIS",
            name="Flexbox main-axis versus cross-axis confusion",
            concept_id="css_flexbox",
            status=MisconceptionStatus.CONFIRMED,
            observation_count=2,
            explanation="justify-content and align-items axes confused.",
            suggested_remedy="Check flex-direction before setting justify-content/align-items.",
        )
    }

    decision = intervention_selector.select_intervention(
        skill_mastery={"css_flexbox": 0.15},
        misconception_history=confirmed_misc,
        activity_attempt_count=3,
        current_scaffolding_level=2,
        independent_success_ratio=0.2,
        last_intervention_successful=False,
        target_concept_id="css_flexbox",
    )

    assert decision.selected_level == ScaffoldingLevel.L4_PARTIAL_IMPL
    assert decision.target_skill == "css_flexbox"
    assert decision.feature_vector["confirmed_misc_count"] == 1.0


# ==============================================================================
# 6. LEARNER STATE MANAGER TESTS (DECISION EXPLAINABILITY & NO-LLM INVARIANT)
# ==============================================================================

def test_state_manager_evaluates_evidence_without_llm():
    state = learner_state_manager.initialize_state(student_id=42)
    assert len(state.skills) == 6

    result = learner_state_manager.process_submission_evidence(
        state=state,
        activity_id=1,
        code="<form><input id='email'></form>",
        is_passed=False,
        was_assisted=False,
        compile_output="Missing form label; <input> missing name attribute",
        test_failures=[{"input": "tag:label", "error": "Missing form label"}],
        target_concept_id="html_forms",
        technology="html",
    )

    assert result["is_passed"] is False
    assert SkillType.HTML_FORMS.value in result["bkt_updates"]
    assert len(result["classified_errors"]) >= 1
    assert "html_forms" in result["ml_diagnostics"]
    assert result["recommended_intervention"] is not None


# ==============================================================================
# 7. INTERVENTION OUTCOME LOGGING & BANDIT REWARD TESTS
# ==============================================================================

def test_outcome_logging_calculates_bandit_rewards():
    record = InterventionLifecycleRecord(
        intervention_id="int-202",
        student_id=42,
        activity_id=1,
        target_skill="event_handling",
        scaffolding_tier=2,
        trigger_reason="missing_prevent_default",
        decision_rationale="Targeted hint on submit event handling",
    )

    evaluated_record = outcome_logger.record_outcome(
        intervention=record,
        attempt_id=2,
        is_passed=True,
        was_assisted=False,
    )
    assert evaluated_record.efficacy_score == 1.0
    assert evaluated_record.subsequent_attempt_independent is True

    evaluated_fail = outcome_logger.record_outcome(
        intervention=record,
        attempt_id=3,
        is_passed=False,
        was_assisted=False,
    )
    assert evaluated_fail.efficacy_score == -0.5
