import json
from unittest.mock import patch
import httpx
import pytest

from ml_models.llm_tutor import LLMTutor, TutorError, TutorResponse


@pytest.fixture
def tutor():
    return LLMTutor(
        model="llama3.2",
        base_url="http://localhost:11434",
        timeout=5.0,
    )


def mock_ollama_response(text="This is a sample Web & Mobile tutor response."):
    return httpx.Response(
        200,
        json={"response": text, "done": True},
        request=httpx.Request("POST", "http://localhost:11434/api/generate"),
    )


def test_generate_explanation_without_approved_content_is_ungrounded(tutor):
    with patch("ml_models.llm_tutor.httpx.post", return_value=mock_ollama_response()) as post_mock:
        result = tutor.generate_explanation(
            concept="CSS Flexbox",
            mastery_percentage=30,
        )

    assert isinstance(result, TutorResponse)
    assert result.response_type == "explanation"
    assert result.model == "llama3.2"
    assert result.is_grounded is False
    assert result.grounding_status == "ungrounded_no_approved_content"
    assert result.grounding_sources == []
    sent_prompt = post_mock.call_args.kwargs["json"]["prompt"]
    assert "NONE SUPPLIED" in sent_prompt


def test_generate_explanation_with_approved_content_is_grounded(tutor):
    approved = "In CSS Flexbox, justify-content aligns along the main axis."
    evidence = {"concept_id": "css_flexbox", "diagnosis_state": "RECURRING_ERROR"}
    with patch("ml_models.llm_tutor.httpx.post", return_value=mock_ollama_response()) as post_mock:
        result = tutor.generate_explanation(
            concept="CSS Flexbox",
            mastery_percentage=45,
            approved_content=approved,
            diagnostic_evidence=evidence,
            grounding_sources=["module_2_flexbox_guide"],
        )

    assert result.is_grounded is True
    assert result.grounding_status == "grounded_in_approved_content"
    assert result.grounding_sources == ["module_2_flexbox_guide"]
    sent_prompt = post_mock.call_args.kwargs["json"]["prompt"]
    assert approved in sent_prompt
    assert "RECURRING_ERROR" in sent_prompt


def test_generate_hint(tutor):
    with patch("ml_models.llm_tutor.httpx.post", return_value=mock_ollama_response()):
        result = tutor.generate_hint(
            question="Why does my form reload the page on submit?",
            student_code="form.addEventListener('submit', () => validate());",
            error_context="EVENT_PREVENT_DEFAULT",
        )

    assert result.response_type == "hint"
    assert result.response
    assert result.is_grounded is False


def test_explain_error(tutor):
    with patch("ml_models.llm_tutor.httpx.post", return_value=mock_ollama_response()):
        result = tutor.explain_error(
            code="const el = document.getElementById('#email');",
            error_category="dom_selector_error",
            error_details="querySelector/getElementById mismatch",
        )

    assert result.response_type == "error_explanation"
    assert result.response


def test_generate_step_by_step(tutor):
    with patch("ml_models.llm_tutor.httpx.post", return_value=mock_ollama_response()):
        result = tutor.generate_step_by_step(
            question="How do I validate an HTML form before fetch()?",
            mastery_percentage=50,
        )

    assert result.response_type == "step_by_step"
    assert result.response


def test_missing_api_key_ignored_by_ollama():
    instance = LLMTutor(api_key="")
    assert instance.client is None

    with patch("ml_models.llm_tutor.httpx.post", return_value=mock_ollama_response()):
        result = instance.generate_explanation("HTML Forms")

    assert isinstance(result, TutorResponse)


def test_invalid_mastery_type_and_range(tutor):
    with pytest.raises(TypeError):
        tutor.generate_explanation("HTML Forms", mastery_percentage="high")  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        tutor.generate_explanation("HTML Forms", mastery_percentage=120)


def test_empty_ollama_response(tutor):
    with patch("ml_models.llm_tutor.httpx.post", return_value=mock_ollama_response("   ")):
        with pytest.raises(TutorError):
            tutor.generate_explanation("DOM Manipulation")


def test_ollama_connection_failure(tutor):
    with patch(
        "ml_models.llm_tutor.httpx.post",
        side_effect=httpx.ConnectError("Simulated Ollama connection failure"),
    ):
        with pytest.raises(TutorError):
            tutor.generate_explanation("DOM Manipulation")


def test_ollama_timeout(tutor):
    with patch(
        "ml_models.llm_tutor.httpx.post",
        side_effect=httpx.TimeoutException("Simulated Ollama timeout"),
    ):
        with pytest.raises(TutorError):
            tutor.generate_explanation("Event Handling")


def test_ollama_malformed_json_and_non_dict_response(tutor):
    bad_json_resp = httpx.Response(
        200,
        content=b"{not valid json",
        request=httpx.Request("POST", "http://localhost:11434/api/generate"),
    )
    with patch("ml_models.llm_tutor.httpx.post", return_value=bad_json_resp):
        with pytest.raises(TutorError):
            tutor.generate_explanation("Form Validation")

    list_json_resp = httpx.Response(
        200,
        content=json.dumps(["unexpected", "list"]).encode("utf-8"),
        headers={"content-type": "application/json"},
        request=httpx.Request("POST", "http://localhost:11434/api/generate"),
    )
    with patch("ml_models.llm_tutor.httpx.post", return_value=list_json_resp):
        with pytest.raises(TutorError):
            tutor.generate_explanation("Form Validation")


def test_ollama_http_404_error(tutor):
    not_found_resp = httpx.Response(
        404,
        json={"error": "model not found"},
        request=httpx.Request("POST", "http://localhost:11434/api/generate"),
    )
    with patch("ml_models.llm_tutor.httpx.post", return_value=not_found_resp):
        with pytest.raises(TutorError):
            tutor.generate_explanation("Form Validation")
