"""
Response Validation and Deterministic Fallbacks for Web and Mobile AI Tutoring.
Validates LLM outputs against pedagogical guardrails and provides deterministic
Web & Mobile fallbacks when external APIs are unavailable.
"""

import json
import re
from typing import List, Optional

from app.ai_tutor.schemas import (
    PracticeOption,
    PracticeQuestionItem,
    PracticeQuestionResponse,
    TutorResponse,
)
from app.core.logging import logger
from app.intelligence.scaffolding import ScaffoldingLevel, WEB_MOBILE_SCAFFOLDS


class ResponseValidator:
    """
    Validates and sanitizes AI tutor outputs for Web and Mobile Application Development.
    """

    @classmethod
    def validate_and_format_hint(
        cls,
        llm_text: str,
        scaffold_level: int,
        pedagogical_strategy: str,
    ) -> TutorResponse:
        cleaned_text = llm_text.strip()

        # Guard against full solution dumps on lower scaffolds (Level < 5)
        if scaffold_level < 5 and len(cleaned_text.splitlines()) > 12 and "<!DOCTYPE html>" in cleaned_text:
            logger.warning("LLM attempted to leak full HTML document on scaffold < 5; sanitizing.")
            cleaned_text = re.sub(
                r"<!DOCTYPE html>[\s\S]*?</html>",
                "<!-- Complete HTML solution omitted to support active learning -->",
                cleaned_text,
                flags=re.IGNORECASE,
            )

        actionable_step = cls._extract_or_generate_actionable_step(cleaned_text, scaffold_level)
        if actionable_step and actionable_step.lower() not in cleaned_text.lower():
            cleaned_text += f"\n\nNext Step: {actionable_step}"

        return TutorResponse(
            success=True,
            is_fallback=False,
            content=cleaned_text,
            actionable_next_step=actionable_step,
            scaffold_level=scaffold_level,
            pedagogical_strategy=pedagogical_strategy,
            fallback_reason=None,
        )

    @classmethod
    def get_fallback_hint(
        cls,
        scaffold_level: int,
        reason: str = "Ollama unavailable",
    ) -> TutorResponse:
        """Supplies a deterministic Web & Mobile hint from the 6-Level Scaffolding engine."""
        level_enum = ScaffoldingLevel(min(max(scaffold_level, 0), 5))
        scaffold = WEB_MOBILE_SCAFFOLDS.get(
            level_enum, WEB_MOBILE_SCAFFOLDS[ScaffoldingLevel.L1_CONCEPTUAL_PROMPT]
        )

        content = scaffold["prompt"]
        if scaffold.get("pseudocode"):
            content += f"\n\nBlueprint:\n```\n{scaffold['pseudocode']}\n```"
        if scaffold.get("code_template"):
            content += f"\n\nWeb Starter Skeleton:\n```html\n{scaffold['code_template']}\n```"

        actionable = cls._extract_or_generate_actionable_step(content, scaffold_level)

        return TutorResponse(
            success=True,
            is_fallback=True,
            content=content,
            actionable_next_step=actionable,
            scaffold_level=scaffold_level,
            pedagogical_strategy=scaffold["intent"],
            fallback_reason=reason,
        )

    @classmethod
    def validate_and_format_error_explanation(
        cls,
        llm_text: str,
    ) -> TutorResponse:
        cleaned_text = llm_text.strip()
        actionable = "Inspect the highlighted HTML element, CSS rule, or JS line and re-test your change."
        if "next step" not in cleaned_text.lower() and "try" not in cleaned_text.lower():
            cleaned_text += f"\n\nRecommended Action: {actionable}"

        return TutorResponse(
            success=True,
            is_fallback=False,
            content=cleaned_text,
            actionable_next_step=actionable,
            scaffold_level=2,
            pedagogical_strategy="Web Error Diagnosis Guidance",
            fallback_reason=None,
        )

    @classmethod
    def get_fallback_error_explanation(
        cls,
        compiler_error: Optional[str] = None,
        runtime_error: Optional[str] = None,
        reason: str = "Ollama unavailable",
    ) -> TutorResponse:
        """Deterministic Web & Mobile error explanation fallback."""
        err_msg = compiler_error or runtime_error or "Unknown validation or runtime discrepancy"
        content = (
            f"Observed Issue: {err_msg}\n\n"
            "Diagnosis: In Web and Mobile applications, common causes include unclosed HTML tags, "
            "missing `<label for='...'>` associations, Flexbox main/cross-axis mismatches, null DOM selectors, "
            "or omitting `event.preventDefault()` on form submit handlers.\n\n"
            "Actionable Step: Check the exact line or selector referenced in the error output and verify the element or state before re-running."
        )

        return TutorResponse(
            success=True,
            is_fallback=True,
            content=content,
            actionable_next_step="Verify your selector/attribute or guard against null DOM references before updating.",
            scaffold_level=2,
            pedagogical_strategy="Deterministic Web Error Remediation",
            fallback_reason=reason,
        )

    @classmethod
    def validate_and_format_simplification(
        cls,
        llm_text: str,
        concept_name: str,
    ) -> TutorResponse:
        cleaned_text = llm_text.strip()
        actionable = f"In your own words, how would you apply {concept_name} in a small HTML/CSS/JS page?"

        return TutorResponse(
            success=True,
            is_fallback=False,
            content=cleaned_text,
            actionable_next_step=actionable,
            scaffold_level=1,
            pedagogical_strategy="Analogical Scaffolding",
            fallback_reason=None,
        )

    @classmethod
    def get_fallback_simplification(
        cls,
        concept_name: str,
        reason: str = "Ollama unavailable",
    ) -> TutorResponse:
        """Deterministic Web & Mobile concept simplification fallback."""
        content = (
            f"Concept: {concept_name}\n\n"
            "Real-World Analogy: Think of a web page like a building: HTML provides the structural rooms and labels, "
            "CSS arranges the furniture and responsive layout (like Flexbox rows and columns), and JavaScript/DOM events "
            "wire up light switches and doors so the page responds when a user clicks or submits a form.\n\n"
            "Minimal Web Snippet:\n"
            "```javascript\n"
            "const form = document.querySelector('#signup-form');\n"
            "form.addEventListener('submit', (event) => {\n"
            "  event.preventDefault();\n"
            "});\n"
            "```"
        )
        return TutorResponse(
            success=True,
            is_fallback=True,
            content=content,
            actionable_next_step="Try connecting a `<label>` and `<input>` or attaching a click/submit listener in a small snippet.",
            scaffold_level=1,
            pedagogical_strategy="Deterministic Analogical Explanation",
            fallback_reason=reason,
        )

    @classmethod
    def validate_and_format_practice_questions(
        cls,
        llm_text: str,
        target_concept: str,
    ) -> PracticeQuestionResponse:
        cleaned = llm_text.strip()
        cleaned = re.sub(r"^```(json)?\s*", "", cleaned, flags=re.MULTILINE)
        cleaned = re.sub(r"\s*```$", "", cleaned, flags=re.MULTILINE)

        try:
            raw_data = json.loads(cleaned)
            if isinstance(raw_data, dict):
                if isinstance(raw_data.get("questions"), list):
                    raw_data = raw_data["questions"]
                elif isinstance(raw_data.get("items"), list):
                    raw_data = raw_data["items"]
                elif "prompt" in raw_data and isinstance(raw_data.get("options"), list):
                    # Ollama's `format: "json"` mode frequently returns a single JSON object.
                    raw_data = [raw_data]

            if not isinstance(raw_data, list) or not raw_data:
                raise ValueError("Expected a non-empty list of questions")

            questions: List[PracticeQuestionItem] = []
            for idx, item in enumerate(raw_data, start=1):
                if not isinstance(item, dict):
                    raise ValueError("Each question must be a JSON object")
                opts = [
                    PracticeOption(id=str(o["id"]), text=str(o["text"]))
                    for o in item.get("options", [])
                    if isinstance(o, dict) and "id" in o and "text" in o
                ]
                if not opts:
                    raise ValueError("Question is missing valid options")
                questions.append(
                    PracticeQuestionItem(
                        question_id=str(item.get("question_id") or f"PQ-{target_concept[:3].upper()}-{idx:02d}"),
                        prompt=str(item.get("prompt", "Analyze the Web & Mobile code snippet:")),
                        options=opts,
                        correct_option_id=str(item.get("correct_option_id", opts[0].id)),
                        explanation=str(item.get("explanation", "Correct based on Web standards.")),
                        target_skill=str(item.get("target_skill", target_concept)),
                        difficulty=str(item.get("difficulty", "Intermediate")),
                        sample_code_snippet=item.get("sample_code_snippet"),
                    )
                )

            return PracticeQuestionResponse(
                success=True,
                is_fallback=False,
                target_concept=target_concept,
                questions=questions,
                fallback_reason=None,
            )

        except Exception as exc:
            logger.warning(f"Failed to parse LLM practice question JSON: {exc}. Using deterministic fallback.")
            return cls.get_fallback_practice_questions(target_concept, reason=f"JSON parse error: {str(exc)}")

    @classmethod
    def get_fallback_practice_questions(
        cls,
        target_concept: str,
        reason: str = "Ollama unavailable",
    ) -> PracticeQuestionResponse:
        """Deterministic Web & Mobile practice question fallback."""
        items = [
            PracticeQuestionItem(
                question_id="PQ-WEB-DET-01",
                prompt="In CSS Flexbox with `flex-direction: column`, which property aligns items horizontally (along the cross axis)?",
                options=[
                    PracticeOption(id="A", text="justify-content"),
                    PracticeOption(id="B", text="align-items"),
                    PracticeOption(id="C", text="flex-wrap"),
                    PracticeOption(id="D", text="text-align"),
                ],
                correct_option_id="B",
                explanation="`justify-content` always aligns along the main axis (vertical in column mode), whereas `align-items` aligns along the cross axis (horizontal in column mode).",
                target_skill="css_flexbox",
                difficulty="Beginner",
                sample_code_snippet=".card-list {\n  display: flex;\n  flex-direction: column;\n  /* Which property centers items horizontally? */\n}",
            ),
            PracticeQuestionItem(
                question_id="PQ-WEB-DET-02",
                prompt="Why should untrusted user input be rendered with `element.textContent` instead of `element.innerHTML`?",
                options=[
                    PracticeOption(id="A", text="textContent automatically converts JSON objects to arrays."),
                    PracticeOption(id="B", text="textContent treats the value as plain text, preventing HTML injection / XSS."),
                    PracticeOption(id="C", text="innerHTML only works inside <form> elements."),
                    PracticeOption(id="D", text="textContent submits the form without calling preventDefault()."),
                ],
                correct_option_id="B",
                explanation="`textContent` inserts plain text without parsing HTML tags, preventing cross-site scripting (XSS) when displaying user-supplied content.",
                target_skill="dom_manipulation",
                difficulty="Intermediate",
                sample_code_snippet="banner.textContent = userMessage;",
            ),
        ]
        return PracticeQuestionResponse(
            success=True,
            is_fallback=True,
            target_concept=target_concept,
            questions=items,
            fallback_reason=reason,
        )

    @staticmethod
    def _extract_or_generate_actionable_step(text: str, level: int) -> str:
        steps = {
            0: "Implement the HTML, CSS, or JavaScript solution and run the validation checks.",
            1: "Reflect on the web standard or layout/DOM behavior and describe your plan in a comment.",
            2: "Inspect the targeted HTML attribute, CSS axis, selector, or event guard.",
            3: "Implement step 2 of the blueprint in your HTML/CSS/JS code.",
            4: "Fill in the TODO section marked inside the partial starter skeleton.",
            5: "Test the worked solution with both valid and empty/invalid inputs to verify edge cases.",
        }
        return steps.get(level, steps[1])
