"""
Progressive Scaffolding Module (Web and Mobile Application Development).

Implements the 6-Level Cognitive Scaffolding Spectrum (L0 to L5)
for HTML5, CSS3, JavaScript, DOM manipulation, Event Handling, and Form Validation.
"""

from enum import Enum
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class ScaffoldingLevel(int, Enum):
    """The 6 progressive cognitive scaffolding tiers."""

    L0_INDEPENDENT = 0       # Independent attempt (zero assistance)
    L1_CONCEPTUAL_PROMPT = 1 # Conceptual prompt (Socratic reflection)
    L2_TARGETED_HINT = 2     # Targeted hint (pinpoints edge case or rule)
    L3_ALGORITHM_GUIDE = 3   # Structured step-by-step blueprint
    L4_PARTIAL_IMPL = 4      # Partial HTML/CSS/JS skeleton with guided blanks
    L5_WORKED_SOLUTION = 5   # Worked reference example with annotations


class ScaffoldingPayload(BaseModel):
    """Delivered scaffolding content for a specific tier."""

    level: int = Field(..., ge=0, le=5)
    level_name: str
    pedagogical_intent: str
    prompt_text: str
    code_template: Optional[str] = None
    pseudocode: Optional[str] = None
    is_independent: bool = False


WEB_MOBILE_SCAFFOLDS: Dict[ScaffoldingLevel, Dict[str, Any]] = {
    ScaffoldingLevel.L0_INDEPENDENT: {
        "level_name": "L0 - Independent Attempt",
        "intent": "Unassisted problem-solving to measure true independent mastery.",
        "prompt": "Solve the Web/Mobile task independently without hints so your mastery estimate reflects unassisted skill.",
        "code_template": None,
        "pseudocode": None,
        "is_independent": True,
    },
    ScaffoldingLevel.L1_CONCEPTUAL_PROMPT: {
        "level_name": "L1 - Conceptual Prompt",
        "intent": "Encourages reflection on web standards, DOM state, or layout axes before coding.",
        "prompt": "Reflect on the underlying web concept: which HTML elements, CSS layout axes, or DOM event flow rules govern the expected behavior here?",
        "code_template": None,
        "pseudocode": None,
        "is_independent": False,
    },
    ScaffoldingLevel.L2_TARGETED_HINT: {
        "level_name": "L2 - Targeted Hint",
        "intent": "Pinpoints common web pitfalls without giving away complete code.",
        "prompt": "Check two common pitfalls: 1) Are element selectors, `for`/`id` pairs, or Flexbox main/cross axes aligned as intended? 2) Are form submissions calling `event.preventDefault()` and updating `textContent` safely?",
        "code_template": None,
        "pseudocode": None,
        "is_independent": False,
    },
    ScaffoldingLevel.L3_ALGORITHM_GUIDE: {
        "level_name": "L3 - Step-by-Step Blueprint",
        "intent": "Presents structured implementation steps for a web interaction.",
        "prompt": (
            "Follow this Web/Mobile implementation blueprint:\n"
            "1. Structure semantic HTML with explicit `<label for='...'>` and `name` attributes.\n"
            "2. Select the target DOM element (`querySelector` / `getElementById`) and verify it is not `null`.\n"
            "3. Attach the event listener using a function reference (`addEventListener('submit', handler)`).\n"
            "4. Call `event.preventDefault()`, validate inputs, and display feedback using `textContent`."
        ),
        "code_template": None,
        "pseudocode": (
            "1. form = document.querySelector('#signup-form')\n"
            "2. form.addEventListener('submit', (event) => {\n"
            "       event.preventDefault()\n"
            "       if (!isValidInput(input.value)) status.textContent = 'Invalid input'\n"
            "   })"
        ),
        "is_independent": False,
    },
    ScaffoldingLevel.L4_PARTIAL_IMPL: {
        "level_name": "L4 - Partial Implementation",
        "intent": "Provides a scaffolded HTML/JS skeleton with guided blanks.",
        "prompt": "Complete the TODO sections in the HTML/JavaScript skeleton below.",
        "code_template": (
            "<form id=\"signup-form\" action=\"/register\" method=\"post\">\n"
            "  <label for=\"email\">Email</label>\n"
            "  <input id=\"email\" name=\"email\" type=\"email\" required>\n"
            "  <p id=\"email-error\"></p>\n"
            "  <button type=\"submit\">Register</button>\n"
            "</form>\n"
            "<script>\n"
            "const form = document.querySelector('#signup-form');\n"
            "form.addEventListener('submit', (event) => {\n"
            "  // TODO: Prevent default page reload\n"
            "  // TODO: Validate email value and set #email-error.textContent\n"
            "});\n"
            "</script>\n"
        ),
        "pseudocode": None,
        "is_independent": False,
    },
    ScaffoldingLevel.L5_WORKED_SOLUTION: {
        "level_name": "L5 - Worked Solution",
        "intent": "Presents a complete Web/Mobile reference example with explanations.",
        "prompt": "Review this complete accessible form and validation handler, noting how semantic HTML, `preventDefault()`, and safe `textContent` updates work together.",
        "code_template": (
            "<form id=\"signup-form\" action=\"/register\" method=\"post\">\n"
            "  <label for=\"email\">Email</label>\n"
            "  <input id=\"email\" name=\"email\" type=\"email\" required>\n"
            "  <p id=\"email-error\" role=\"alert\"></p>\n"
            "  <button type=\"submit\">Register</button>\n"
            "</form>\n"
            "<script>\n"
            "const form = document.querySelector('#signup-form');\n"
            "const emailInput = document.getElementById('email');\n"
            "const errorEl = document.getElementById('email-error');\n\n"
            "form.addEventListener('submit', (event) => {\n"
            "  event.preventDefault();\n"
            "  const value = emailInput.value.trim();\n"
            "  if (!value.includes('@') || !value.includes('.')) {\n"
            "    errorEl.textContent = 'Please enter a valid email address.';\n"
            "    return;\n"
            "  }\n"
            "  errorEl.textContent = '';\n"
            "});\n"
            "</script>\n"
        ),
        "pseudocode": None,
        "is_independent": False,
    },
}


class ProgressiveScaffoldingEngine:
    """
    Coordinates delivery of the 6-Level Scaffolding Spectrum for Web and Mobile
    Application Development.
    """

    @classmethod
    def get_scaffolding(cls, level: ScaffoldingLevel) -> ScaffoldingPayload:
        """Retrieves verified scaffolding content for a specified level."""
        data = WEB_MOBILE_SCAFFOLDS.get(
            level, WEB_MOBILE_SCAFFOLDS[ScaffoldingLevel.L1_CONCEPTUAL_PROMPT]
        )
        return ScaffoldingPayload(
            level=level.value,
            level_name=data["level_name"],
            pedagogical_intent=data["intent"],
            prompt_text=data["prompt"],
            code_template=data.get("code_template"),
            pseudocode=data.get("pseudocode"),
            is_independent=data.get("is_independent", False),
        )

    @classmethod
    async def get_scaffolding_hint(
        cls,
        tier: int,
        problem_title: str,
        problem_description: str,
        student_code: str,
        fallback_content: Optional[Dict[str, str]] = None,
        error_context: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Compatibility helper for the `/tutoring/scaffold` route."""
        clamped = min(max(int(tier or 1), 1), 4)
        level_enum = ScaffoldingLevel(clamped)
        scaffold = cls.get_scaffolding(level_enum)
        fallback_key = f"tier_{clamped}"
        hint_text = (
            fallback_content.get(fallback_key)
            if fallback_content and fallback_key in fallback_content
            else scaffold.prompt_text
        )
        if error_context:
            hint_text = f"{hint_text}\n\nContext observed: {error_context}"

        return {
            "level": clamped,
            "title": f"{scaffold.level_name}: {problem_title}",
            "hint_text": hint_text,
            "code_template": scaffold.code_template,
            "code_snippet": scaffold.code_template,
            "is_llm_generated": False,
            "pedagogical_strategy": scaffold.pedagogical_intent,
        }


scaffolding_engine = ProgressiveScaffoldingEngine()
