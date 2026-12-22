"""
Ollama Tutor Module (Bounded ML Companion)
IITPals - Web and Mobile Application Development

Uses a locally hosted Ollama model via HTTP (`httpx`) to draft bounded
explanations, hints, error explanations, and step-by-step guidance.

Strict Pedagogical & Architectural Boundaries:
1. This module is NOT an authoritative assessment evaluator.
2. It must NEVER determine code correctness, assign mastery scores, or
   independently declare misconceptions.
3. Team 3 owns personalised tutoring and teaching interventions; this module
   only provides bounded Ollama-backed generation when requested.
4. Grounding integrity: `is_grounded` is True ONLY when non-empty
   `approved_content` is explicitly supplied. It never claims grounding when
   approved course content is absent.
"""

from dataclasses import dataclass, field
import json
import os
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
import httpx


load_dotenv()


class TutorError(Exception):
    """Raised when the Ollama tutor cannot generate a valid response."""


@dataclass
class TutorResponse:
    response: str
    response_type: str
    model: str
    is_grounded: bool = False
    grounding_status: str = "ungrounded_no_approved_content"
    grounding_sources: List[str] = field(default_factory=list)


class LLMTutor:
    """
    Ollama-powered tutoring helper for Web and Mobile Application Development.

    Environment variables:
        OLLAMA_BASE_URL (default: http://localhost:11434)
        OLLAMA_MODEL (default: llama3.2)

    No network request is executed on initialization.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,  # Legacy compatibility arg; unused by Ollama
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 120.0,
    ):
        del api_key  # Explicitly ignored; Ollama runs locally without API keys
        self.client = None

        self.model = (
            model
            or os.getenv("OLLAMA_MODEL")
            or "llama3.2"
        ).strip()

        self.base_url = (
            base_url
            or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        ).strip().rstrip("/")

        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
            raise TypeError("timeout must be a number")
        self.timeout = float(timeout)

        if not self.model:
            raise ValueError("Ollama model name cannot be empty")

        if not self.base_url:
            raise ValueError("Ollama base URL cannot be empty")

        if self.timeout <= 0:
            raise ValueError("timeout must be greater than zero")

    def _generate(
        self,
        prompt: str,
        response_type: str,
        *,
        approved_content: Optional[str] = None,
        grounding_sources: Optional[List[str]] = None,
    ) -> TutorResponse:
        """
        Send a prompt to Ollama `/api/generate` and validate the response payload.
        """
        if not isinstance(prompt, str) or not prompt.strip():
            raise TutorError("The tutor prompt cannot be empty.")

        has_approved_content = (
            isinstance(approved_content, str) and bool(approved_content.strip())
        )
        sources = list(grounding_sources or [])
        if has_approved_content and not sources:
            sources = ["supplied_approved_course_content"]

        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
        }

        try:
            result = httpx.post(
                url,
                json=payload,
                timeout=self.timeout,
            )
            result.raise_for_status()
            data = result.json()

            if not isinstance(data, dict):
                raise TutorError("Ollama returned a malformed response structure.")

            answer = data.get("response")
            if not isinstance(answer, str) or not answer.strip():
                raise TutorError("Ollama returned an empty or invalid response.")

            return TutorResponse(
                response=answer.strip(),
                response_type=response_type,
                model=self.model,
                is_grounded=has_approved_content,
                grounding_status=(
                    "grounded_in_approved_content"
                    if has_approved_content
                    else "ungrounded_no_approved_content"
                ),
                grounding_sources=sources if has_approved_content else [],
            )

        except TutorError:
            raise
        except httpx.ConnectError as exc:
            raise TutorError(
                "Unable to connect to Ollama. Check whether the Ollama server is "
                "running and verify OLLAMA_BASE_URL."
            ) from exc
        except httpx.TimeoutException as exc:
            raise TutorError(
                "Ollama request timed out while generating a response."
            ) from exc
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status == 404:
                msg = (
                    f"Ollama model '{self.model}' was not found. "
                    "Verify the model name on the local Ollama server."
                )
            else:
                msg = f"Ollama returned HTTP status {status}."
            raise TutorError(msg) from exc
        except (ValueError, TypeError) as exc:
            raise TutorError("Ollama returned malformed JSON or invalid data.") from exc
        except httpx.RequestError as exc:
            raise TutorError(f"Unable to complete Ollama request: {exc}") from exc
        except Exception as exc:
            raise TutorError(f"Unable to generate tutor response: {exc}") from exc

    @staticmethod
    def _format_grounding_section(
        approved_content: Optional[str],
        diagnostic_evidence: Optional[Dict[str, Any]],
    ) -> str:
        content_block = (
            approved_content.strip()
            if isinstance(approved_content, str) and approved_content.strip()
            else "NONE SUPPLIED - Do NOT claim this response is grounded in approved course materials."
        )
        evidence_block = (
            json.dumps(diagnostic_evidence, indent=2, default=str)
            if diagnostic_evidence
            else "NONE SUPPLIED"
        )
        return (
            f"Approved Course Content:\n{content_block}\n\n"
            f"Structured Diagnostic Evidence (authoritative ML input):\n{evidence_block}\n"
        )

    def generate_explanation(
        self,
        concept: str,
        mastery_percentage: float = 0.0,
        approved_content: Optional[str] = None,
        diagnostic_evidence: Optional[Dict[str, Any]] = None,
        grounding_sources: Optional[List[str]] = None,
    ) -> TutorResponse:
        if not isinstance(concept, str) or not concept.strip():
            raise ValueError("concept must be a non-empty string")
        self._validate_mastery(mastery_percentage)

        grounding_section = self._format_grounding_section(
            approved_content, diagnostic_evidence
        )

        prompt = f"""
You are a bounded tutor assistant for a Web and Mobile Application Development course
covering HTML5, CSS3, JavaScript, DOM manipulation, browser events, forms, REST APIs,
and responsive web development.

Concept: {concept.strip()}
Supplied learner mastery estimate: {mastery_percentage}%

{grounding_section}

Strict Instructions:
1. Explain the concept in clear, beginner-friendly language adapted to the supplied mastery level.
2. Use practical Web/Mobile development examples (HTML, CSS, JS, DOM, events, forms, APIs, responsive design).
3. Do NOT evaluate or re-grade submissions, do NOT assign or modify mastery scores, and do NOT declare new misconceptions independently.
4. Rely on the supplied Approved Course Content and Structured Diagnostic Evidence when present.
5. If Approved Course Content is NONE SUPPLIED, explicitly note that no approved reference snippet was attached rather than claiming curriculum grounding.
"""
        return self._generate(
            prompt,
            "explanation",
            approved_content=approved_content,
            grounding_sources=grounding_sources,
        )

    def generate_hint(
        self,
        question: str,
        student_code: str = "",
        error_context: str = "",
        approved_content: Optional[str] = None,
        diagnostic_evidence: Optional[Dict[str, Any]] = None,
        grounding_sources: Optional[List[str]] = None,
    ) -> TutorResponse:
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question must be a non-empty string")

        grounding_section = self._format_grounding_section(
            approved_content, diagnostic_evidence
        )

        prompt = f"""
You are a bounded hint assistant for Web and Mobile Application Development.

Student task/question:
{question.strip()}

Student code:
{student_code or "Not provided"}

Diagnosed error context:
{error_context or "Not provided"}

{grounding_section}

Strict Instructions:
1. Give one concise, actionable hint focused on the relevant Web/Mobile concept.
2. Do NOT provide the complete solution or rewrite the full code.
3. Do NOT assign correctness grades, mastery levels, or independent misconception labels.
4. Ground the hint in the supplied Approved Course Content and Structured Diagnostic Evidence when present.
"""
        return self._generate(
            prompt,
            "hint",
            approved_content=approved_content,
            grounding_sources=grounding_sources,
        )

    def explain_error(
        self,
        code: str,
        error_category: str,
        error_details: str = "",
        approved_content: Optional[str] = None,
        diagnostic_evidence: Optional[Dict[str, Any]] = None,
        grounding_sources: Optional[List[str]] = None,
    ) -> TutorResponse:
        if not isinstance(error_category, str) or not error_category.strip():
            raise ValueError("error_category must be a non-empty string")

        grounding_section = self._format_grounding_section(
            approved_content, diagnostic_evidence
        )

        prompt = f"""
You are a bounded error-explanation assistant for Web and Mobile Application Development.

Student code:
{code or "Not provided"}

Supplied error category:
{error_category.strip()}

Supplied error details:
{error_details or "No additional details provided"}

{grounding_section}

Strict Instructions:
1. Explain what the supplied error category means in Web/Mobile development (HTML, CSS, JS, DOM, events, forms, APIs, responsive design).
2. Suggest how to investigate and fix the issue without judging overall learner mastery.
3. Do NOT invent unverified test failures or claim certainty when evidence is limited.
4. Distinguish between the supplied error evidence and potential causes.
"""
        return self._generate(
            prompt,
            "error_explanation",
            approved_content=approved_content,
            grounding_sources=grounding_sources,
        )

    def generate_step_by_step(
        self,
        question: str,
        mastery_percentage: float = 0.0,
        approved_content: Optional[str] = None,
        diagnostic_evidence: Optional[Dict[str, Any]] = None,
        grounding_sources: Optional[List[str]] = None,
    ) -> TutorResponse:
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question must be a non-empty string")
        self._validate_mastery(mastery_percentage)

        grounding_section = self._format_grounding_section(
            approved_content, diagnostic_evidence
        )

        prompt = f"""
You are a bounded step-by-step guidance assistant for Web and Mobile Application Development.

Student question:
{question.strip()}

Supplied mastery estimate: {mastery_percentage}%

{grounding_section}

Strict Instructions:
1. Break the Web/Mobile development problem into small conceptual steps.
2. Match the technology in the question (HTML, CSS, JavaScript, DOM, Events, Forms, REST APIs, Responsive Design).
3. Do NOT grade submissions, modify mastery scores, or claim approved-content grounding if none was supplied.
"""
        return self._generate(
            prompt,
            "step_by_step",
            approved_content=approved_content,
            grounding_sources=grounding_sources,
        )

    @staticmethod
    def _validate_mastery(mastery_percentage: float) -> None:
        if isinstance(mastery_percentage, bool) or not isinstance(
            mastery_percentage, (int, float)
        ):
            raise TypeError("mastery_percentage must be a number")
        if not 0 <= mastery_percentage <= 100:
            raise ValueError("mastery_percentage must be between 0 and 100")


llm_tutor = LLMTutor()

__all__ = ["LLMTutor", "TutorError", "TutorResponse", "llm_tutor"]
