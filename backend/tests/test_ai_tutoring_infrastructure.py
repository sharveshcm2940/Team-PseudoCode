"""
Comprehensive Test Suite for Web and Mobile Application Development AI Tutoring Infrastructure.
Validates Ollama client resilience, context retrieval, learner-state integration,
prompt templates, teaching guardrails, deterministic fallbacks, and API endpoints.
"""

from unittest.mock import AsyncMock
import pytest

from app.ai_tutor.context_retriever import ContextRetriever
from app.ai_tutor.ollama_client import OllamaClient
from app.ai_tutor.learner_state_bridge import LearnerStateBridge
from app.ai_tutor.orchestrator import TutorOrchestrator
from app.ai_tutor.prompt_templates import (
    build_concept_simplification_prompt,
    build_error_explanation_prompt,
    build_hint_prompt,
    build_practice_question_prompt,
)
from app.ai_tutor.response_validator import ResponseValidator
from app.ai_tutor.schemas import (
    CodeExecutionEvidence,
    ErrorExplanationRequest,
    HintRequest,
    TutorContext,
)


def test_ollama_client_unconfigured_state():
    unconfigured_client = OllamaClient(base_url="", model_name="")
    assert not unconfigured_client.is_configured


@pytest.mark.asyncio
async def test_ollama_client_health_check_when_unconfigured():
    unconfigured_client = OllamaClient(base_url="", model_name="")
    health = await unconfigured_client.check_health()
    assert health["status"] == "unconfigured"
    assert not health["is_healthy"]
    assert "fallback" in health["message"]


@pytest.mark.asyncio
async def test_ollama_client_generate_content_when_unconfigured():
    unconfigured_client = OllamaClient(base_url="", model_name="")
    result = await unconfigured_client.generate_content("Explain CSS Flexbox")
    assert not result["success"]
    assert result["is_unconfigured"]
    assert "not configured" in result["error"]


def test_context_retriever_builds_complete_context():
    retriever = ContextRetriever()
    evidence = CodeExecutionEvidence(
        has_evidence=True,
        status="Validation Error",
        stderr="Missing form label: input control has no associated <label for='...'>.",
    )
    ctx = retriever.build_context(
        student_id=101,
        scaffold_level=2,
        current_code="<form><input id='email'></form>",
        execution_evidence=evidence,
    )

    assert ctx.student_id == 101
    assert ctx.subject == "Web and Mobile Application Development"
    assert ctx.topic == "HTML Forms"
    assert ctx.scaffold_level == 2
    assert ctx.execution_evidence.has_evidence
    assert "Missing form label" in ctx.execution_evidence.stderr
    assert "html_forms" in ctx.estimated_mastery


def test_learner_state_bridge_proficiency_categorization():
    assert LearnerStateBridge._calculate_proficiency_label(0.90) == "Mastered"
    assert LearnerStateBridge._calculate_proficiency_label(0.70) == "Competent"
    assert LearnerStateBridge._calculate_proficiency_label(0.50) == "Developing"
    assert LearnerStateBridge._calculate_proficiency_label(0.25) == "Novice"


def test_prompt_templates_embed_web_pedagogical_rules():
    ctx = TutorContext(
        student_id=1,
        topic="Event Handling",
        scaffold_level=1,
        current_code="form.addEventListener('submit', () => {});",
    )

    hint_prompt = build_hint_prompt(ctx)
    assert "Assistance Level: 1" in hint_prompt
    assert "ONE actionable hint" in hint_prompt
    assert "Conclude with an explicit prompt" in hint_prompt

    error_prompt = build_error_explanation_prompt(
        context=ctx,
        compiler_error="Page reloaded on form submit; missing event.preventDefault()",
    )
    assert "ACTUAL VERIFIED ERROR EVIDENCE" in error_prompt
    assert "preventDefault()" in error_prompt
    assert "Do NOT rewrite the student's entire implementation" in error_prompt

    concept_prompt = build_concept_simplification_prompt(
        context=ctx,
        concept_name="Event Bubbling",
    )
    assert "Event Bubbling" in concept_prompt
    assert "HTML, CSS, or JavaScript" in concept_prompt

    practice_prompt = build_practice_question_prompt(
        context=ctx,
        target_concept="event_handling",
        difficulty="Intermediate",
    )
    assert "strict JSON" in practice_prompt
    assert "event_handling" in practice_prompt


def test_response_validator_sanitizes_complete_html_on_scaffold_below_5():
    leaked_lines = "\n".join(
        [
            "Here is the full document:",
            "<!DOCTYPE html>",
            "<html>",
            "<head><title>Form</title></head>",
            "<body>",
            "<form>",
            "<label for='email'>Email</label>",
            "<input id='email' name='email'>",
            "<button>Submit</button>",
            "</form>",
            "</body>",
            "</html>",
            "Try this.",
        ]
    )
    response = ResponseValidator.validate_and_format_hint(
        llm_text=leaked_lines,
        scaffold_level=2,
        pedagogical_strategy="Targeted Hint",
    )
    assert response.success
    assert "<!DOCTYPE html>" not in response.content
    assert "Complete HTML solution omitted" in response.content
    assert response.actionable_next_step is not None


def test_response_validator_practice_question_json_parsing():
    markdown_json = """```json
    [
      {
        "question_id": "PQ-WEB-01",
        "prompt": "What does event.preventDefault() prevent inside a form submit listener?",
        "options": [
          {"id": "A", "text": "DOM rendering"},
          {"id": "B", "text": "Default browser form submission and page reload"}
        ],
        "correct_option_id": "B",
        "explanation": "preventDefault() stops the browser's default submit navigation.",
        "target_skill": "event_handling",
        "difficulty": "Beginner"
      }
    ]
    ```"""
    parsed = ResponseValidator.validate_and_format_practice_questions(
        llm_text=markdown_json,
        target_concept="event_handling",
    )
    assert parsed.success
    assert not parsed.is_fallback
    assert len(parsed.questions) == 1
    assert parsed.questions[0].correct_option_id == "B"


def test_fallback_hint_generation():
    fallback = ResponseValidator.get_fallback_hint(scaffold_level=1)
    assert fallback.is_fallback
    assert "HTML" in fallback.content or "CSS" in fallback.content
    assert fallback.actionable_next_step is not None


def test_fallback_error_explanation():
    fallback = ResponseValidator.get_fallback_error_explanation(
        runtime_error="Cannot read properties of null (reading 'textContent')"
    )
    assert fallback.is_fallback
    assert "selector" in fallback.content.lower()
    assert fallback.actionable_next_step is not None


def test_fallback_practice_questions():
    fallback = ResponseValidator.get_fallback_practice_questions(target_concept="css_flexbox")
    assert fallback.is_fallback
    assert len(fallback.questions) >= 1
    assert fallback.questions[0].options[0].id == "A"


@pytest.mark.asyncio
async def test_orchestrator_scaffolded_hint_fallback():
    unconfigured_client = OllamaClient(base_url="", model_name="")
    orchestrator = TutorOrchestrator(client=unconfigured_client)
    req = HintRequest(
        student_id=1,
        scaffold_level=1,
        current_code="<form><input></form>",
    )
    response = await orchestrator.provide_scaffolded_hint(request=req, db=None)
    assert response.success
    assert response.is_fallback
    assert response.scaffold_level == 1
    assert response.actionable_next_step is not None


@pytest.mark.asyncio
async def test_orchestrator_explain_error_with_mock_llm():
    mock_client = OllamaClient(base_url="http://127.0.0.1:9", model_name="mock")
    mock_client.generate_content = AsyncMock(
        return_value={
            "success": True,
            "text": "The selector `#email` returned null because `getElementById` expects `'email'` without `#`.",
            "raw_response": {},
            "error": None,
            "is_unconfigured": False,
        }
    )

    orchestrator = TutorOrchestrator(client=mock_client)
    req = ErrorExplanationRequest(
        student_id=1,
        code="document.getElementById('#email').textContent = 'Hi';",
        runtime_error="TypeError: Cannot set properties of null",
    )
    response = await orchestrator.explain_code_error(request=req, db=None)
    assert response.success
    assert not response.is_fallback
    assert "getElementById" in response.content
    assert response.actionable_next_step is not None


def test_api_tutoring_health_endpoint(client):
    res = client.get("/api/v1/tutoring/health")
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "orchestrator_status" in data["data"]


def test_api_tutoring_hint_endpoint(client):
    payload = {
        "student_id": 1,
        "scaffold_level": 1,
        "current_code": "<form><input type='email'></form>",
    }
    res = client.post("/api/v1/tutoring/hint", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["data"]["scaffold_level"] == 1
    assert "content" in data["data"]
    assert "actionable_next_step" in data["data"]


def test_api_tutoring_explain_error_endpoint(client):
    payload = {
        "student_id": 1,
        "code": "const el = document.getElementById('#btn');",
        "runtime_error": "TypeError: Cannot read properties of null",
    }
    res = client.post("/api/v1/tutoring/explain-error", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "content" in data["data"]


def test_api_tutoring_simplify_concept_endpoint(client):
    payload = {
        "student_id": 1,
        "concept_name": "CSS Flexbox Main Axis",
        "student_question": "What is the difference between justify-content and align-items?",
    }
    res = client.post("/api/v1/tutoring/simplify-concept", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "content" in data["data"]


def test_api_tutoring_practice_questions_endpoint(client):
    payload = {
        "student_id": 1,
        "target_concept": "css_flexbox",
        "difficulty": "Beginner",
        "count": 2,
    }
    res = client.post("/api/v1/tutoring/practice-questions", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert len(data["data"]["questions"]) >= 1
    assert data["data"]["questions"][0]["target_skill"] != ""


def test_api_tutoring_diagnose_endpoint(client):
    payload = {
        "code": "<img src='photo.jpg'>",
        "problem_id": 1,
        "compiler_error": "",
        "failing_test_input": "",
    }
    res = client.post("/api/v1/tutoring/diagnose", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    codes = [m["rule_code"] for m in data["data"]["misconceptions_detected"]]
    assert "HTML_MISSING_ALT" in codes


def test_ollama_client_uses_configured_timeout():
    from app.core.config import settings

    c = OllamaClient()
    assert c.timeout_seconds == settings.OLLAMA_TIMEOUT_SECONDS
    assert c.timeout_seconds >= 60.0


def test_response_validator_practice_question_ollama_object_formats():
    single_obj = """{
      "question_id": "PQ-SINGLE",
      "prompt": "Which property aligns items along the cross axis in Flexbox?",
      "options": [{"id": "A", "text": "align-items"}, {"id": "B", "text": "justify-content"}],
      "correct_option_id": "A",
      "explanation": "align-items aligns along the cross axis.",
      "target_skill": "css_flexbox",
      "difficulty": "Beginner"
    }"""
    res_single = ResponseValidator.validate_and_format_practice_questions(single_obj, "css_flexbox")
    assert not res_single.is_fallback
    assert len(res_single.questions) == 1
    assert res_single.questions[0].correct_option_id == "A"

    wrapped_obj = """{"questions": [{
      "prompt": "Why use textContent instead of innerHTML for user input?",
      "options": [{"id": "A", "text": "Prevents XSS"}, {"id": "B", "text": "Faster SQL"}],
      "correct_option_id": "A"
    }]}"""
    res_wrapped = ResponseValidator.validate_and_format_practice_questions(wrapped_obj, "dom_manipulation")
    assert not res_wrapped.is_fallback
    assert len(res_wrapped.questions) == 1

    empty_list = "[]"
    res_empty = ResponseValidator.validate_and_format_practice_questions(empty_list, "html_forms")
    assert res_empty.is_fallback


def test_learner_state_bridge_misconceptions_are_db_backed_and_scoped(db_session):
    from app.content.seed_data import seed_initial_content
    from app.models.attempt import Attempt
    from app.models.code_submission import CodeSubmission
    from app.models.student import Student

    seed_initial_content(db_session)
    s1 = Student(external_id="BR001", full_name="Student One", email="br1@example.com", is_active=True)
    s2 = Student(external_id="BR002", full_name="Student Two", email="br2@example.com", is_active=True)
    db_session.add_all([s1, s2])
    db_session.flush()

    # Two failed attempts across two distinct activities for s1 with the same bug (<img without alt)
    for act_id in (1, 2):
        att = Attempt(student_id=s1.id, activity_id=act_id, is_correct=False, score=0.0)
        db_session.add(att)
        db_session.flush()
        db_session.add(
            CodeSubmission(
                attempt_id=att.id,
                student_id=s1.id,
                activity_id=act_id,
                source_code="<img src='a.png'>",
                language="html",
            )
        )
    db_session.commit()

    bridge = LearnerStateBridge()
    p1 = bridge.get_learner_cognitive_profile(db=db_session, student_id=s1.id)
    p2 = bridge.get_learner_cognitive_profile(db=db_session, student_id=s2.id)
    p_none = bridge.get_learner_cognitive_profile(db=None, student_id=s1.id)

    assert len(p1["confirmed_misconceptions"]) == 1
    assert p2["confirmed_misconceptions"] == []
    assert p2["candidate_misconceptions"] == []
    assert p_none["confirmed_misconceptions"] == []


def test_submit_tracks_prior_hint_assistance_and_historical_diagnostics(client, db_session):
    from app.content.seed_data import seed_initial_content
    from app.models.activity import Activity
    from app.models.attempt import Attempt
    from app.models.intervention import Intervention
    from app.models.learner_skill_state import LearnerSkillState
    from app.models.student import Student

    seed_initial_content(db_session)
    act1 = db_session.query(Activity).filter(Activity.id == 1).first()
    st = Student(external_id="AS001", full_name="Assisted Learner", email="as1@example.com", is_active=True)
    db_session.add(st)
    db_session.commit()

    # 1. Two failed submissions on activity 1 -> historical ML diagnostics should reflect >= 2 evidence
    bad_html = "<form><input id='email' type='email'></form>"
    r1 = client.post("/api/v1/execution/submit", json={"learner_id": st.id, "problem_id": 1, "code": bad_html, "language": "html"})
    r2 = client.post("/api/v1/execution/submit", json={"learner_id": st.id, "problem_id": 1, "code": bad_html, "language": "html"})
    assert r1.status_code == 200 and r2.status_code == 200
    diag_items = r2.json()["data"]["ml_diagnostics"]["concept_diagnostics"]
    html_forms_diag = next(d for d in diag_items if d["concept_id"] == "html_forms")
    assert html_forms_diag["evidence_count"] >= 2

    # 2. Student requests a Tier 3 hint before passing activity 1
    db_session.add(
        Intervention(
            student_id=st.id,
            topic_id=act1.topic_id,
            activity_id=1,
            intervention_type="blueprint",
            scaffolding_tier=3,
            trigger_reason="student_requested",
            hint_content="Use label + name",
            is_llm_generated=False,
        )
    )
    db_session.commit()

    good_html = "<form action='/register' method='post'><label for='email'>Email</label><input id='email' name='email' type='email' required><button type='submit'>Register</button></form>"
    r3 = client.post("/api/v1/execution/submit", json={"learner_id": st.id, "problem_id": 1, "code": good_html, "language": "html"})
    assert r3.status_code == 200
    assert r3.json()["data"]["is_passed"] is True

    latest = (
        db_session.query(Attempt)
        .filter(Attempt.student_id == st.id, Attempt.activity_id == 1)
        .order_by(Attempt.id.desc())
        .first()
    )
    assert latest.was_assisted is True
    assert latest.scaffolding_level_accessed == 3
    assert latest.attempt_number == 3

    skill = db_session.query(LearnerSkillState).filter(LearnerSkillState.student_id == st.id, LearnerSkillState.topic_id == act1.topic_id).first()
    assert skill.assisted_success_count == 1
    assert skill.independent_success_count == 0
