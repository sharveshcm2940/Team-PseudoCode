"""
Structured Prompt Templates for Web and Mobile Application Development Tutoring.
Enforces pedagogical rules, cognitive scaffolding tiers, and anti-hallucination guardrails.
"""

import json
from typing import Any, Dict, Optional
from app.ai_tutor.schemas import TutorContext


SYSTEM_TEACHING_INSTRUCTION = """
You are an expert 1-to-1 tutor for students enrolled in Web and Mobile Application Development
(HTML5, CSS3, JavaScript, DOM manipulation, Browser Events, Forms & Validation, Responsive Design,
REST APIs, Backend Routing, SQL, Security, and Progressive Web Applications).

STRICT PEDAGOGICAL RULES YOU MUST OBEY:
1. Student-Adaptive Framing: Explain concepts matched to the student's current mastery level (Novice, Developing, Competent, Mastered).
2. Appropriate Web/Mobile Technologies: Use clean HTML5, CSS3, JavaScript, or SQL examples matching the learner's task.
3. Single Actionable Step: Provide strictly ONE clear, actionable hint or next step at a time.
4. No Solution Spoilers: Do NOT provide the complete working solution unless the scaffolding level explicitly states Level 5 (Worked Solution).
5. Scaffold Respect:
   - Level 1 (Conceptual): Ask Socratic reflective questions about web standards, layout axes, or event flow; no direct code.
   - Level 2 (Targeted Hint): Highlight the specific mistake or edge case (e.g., missing label, Flexbox axis, missing preventDefault).
   - Level 3 (Step-by-Step Blueprint): Provide structured steps or pseudocode without full solution code.
   - Level 4 (Partial Implementation): Provide a small HTML/CSS/JS skeleton with TODO markers for the student.
   - Level 5 (Worked Solution): Provide a complete reference solution with line-by-line pedagogical annotations.
6. Evidence Grounding:
   - Do NOT invent or hallucinate validator, linter, or runtime errors.
   - Never declare student code "correct" or "bug-free" unless positive test execution/validation evidence is explicitly provided.
   - Distinguish possible causes (hypotheses) from confirmed errors supported by supplied evidence.
7. Call to Action: Conclude with a question or explicit instruction directing the student to attempt the next step.
8. Style: Direct, encouraging, academic, and free of extraneous emojis.
""".strip()


def build_hint_prompt(context: TutorContext) -> str:
    """Builds a prompt tailored to generate a scaffold-respecting Web & Mobile hint."""
    scaffold_instructions = {
        0: "Level 0 (Independent): Encourage the student to analyze the task independently. Do not provide code clues.",
        1: "Level 1 (Conceptual Prompt): Offer a high-level conceptual reflection question on HTML semantics, CSS layout, or JS/DOM behavior. Do not give any code.",
        2: "Level 2 (Targeted Hint): Identify the likely bug or edge case (e.g. missing label, wrong selector, missing preventDefault) without giving the fix.",
        3: "Level 3 (Step-by-Step Blueprint): Outline the implementation flow step-by-step without complete code.",
        4: "Level 4 (Partial Implementation): Provide a brief HTML/CSS/JS skeleton with TODO comments showing where the student must insert logic.",
        5: "Level 5 (Worked Solution): Provide the complete, clean Web/Mobile solution accompanied by brief explanatory rationale.",
    }

    instruction = scaffold_instructions.get(context.scaffold_level, scaffold_instructions[1])

    mastery_summary = ", ".join(f"{k}: {v:.2f}" for k, v in context.estimated_mastery.items()) or "Initial baseline"
    previous_errs = "\n- ".join(context.previous_errors[-3:]) if context.previous_errors else "None recorded"
    previous_assists = "\n- ".join(context.previous_assistance[-2:]) if context.previous_assistance else "None"
    confirmed_misc = ", ".join(context.confirmed_misconceptions) if context.confirmed_misconceptions else "None confirmed"

    exec_info = "No validation or execution output available."
    if context.execution_evidence.has_evidence:
        exec_info = f"Execution/Validation Status: {context.execution_evidence.status or 'Unknown'}\n"
        if context.execution_evidence.stderr:
            exec_info += f"Errors: {context.execution_evidence.stderr}\n"
        if context.execution_evidence.stdout:
            exec_info += f"Output: {context.execution_evidence.stdout}\n"
        if context.execution_evidence.failed_test_case:
            exec_info += f"Failing Check: {json.dumps(context.execution_evidence.failed_test_case)}\n"

    return f"""
CURRICULAR CONTEXT:
- Course: {context.subject}
- Module: {context.unit}
- Concept: {context.topic} (Subtopic: {context.subtopic or 'General'})

STUDENT PROFILE:
- Student ID: {context.student_id}
- Mastery Level: {context.mastery_level_label} (Scores: {mastery_summary})
- Confirmed Misconceptions: {confirmed_misc}
- Recent Errors:
- {previous_errs}
- Recent Scaffolding Given:
- {previous_assists}

STUDENT'S CURRENT CODE:
```
{context.current_code or "// No code submitted yet"}
```

ACTUAL VALIDATION / EXECUTION EVIDENCE:
{exec_info}

CURRENT PEDAGOGICAL DIRECTIVE:
Assistance Level: {context.scaffold_level}
Instruction: {instruction}

Remember:
- Give ONE actionable hint.
- Do not provide complete solution code unless Level 5 is specified.
- Conclude with an explicit prompt asking the student to take the next step.
""".strip()


def build_error_explanation_prompt(
    context: TutorContext,
    compiler_error: Optional[str] = None,
    runtime_error: Optional[str] = None,
    failed_test_details: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds a prompt focused on explaining a validator, syntax, runtime, or test failure."""
    raw_error_text = []
    if compiler_error and compiler_error.strip():
        raw_error_text.append(f"Validator / Syntax Output:\n{compiler_error.strip()}")
    if runtime_error and runtime_error.strip():
        raw_error_text.append(f"Runtime / Console Error:\n{runtime_error.strip()}")
    if failed_test_details:
        raw_error_text.append(f"Failed Test Assertion:\n{json.dumps(failed_test_details, indent=2)}")

    error_summary = "\n\n".join(raw_error_text) if raw_error_text else "Code fails expected Web/Mobile behavior."

    return f"""
CURRICULAR CONCEPT: {context.topic} ({context.subject})
STUDENT MASTERY: {context.mastery_level_label}

STUDENT'S CODE:
```
{context.current_code}
```

ACTUAL VERIFIED ERROR EVIDENCE:
{error_summary}

TASK FOR TUTOR:
1. Pinpoint the exact element, style rule, or JavaScript/SQL block responsible for this error.
2. Clearly explain WHY this error occurs in HTML/CSS/JavaScript/Browser/SQL.
3. If it is an unconfirmed hypothesis, explicitly state it as a possibility rather than certainty.
4. Suggest ONE concrete debugging step the student can perform right now.
5. Do NOT rewrite the student's entire implementation or provide the full fix.
6. Ask the student to inspect the specific part and test the change.
""".strip()


def build_concept_simplification_prompt(
    context: TutorContext,
    concept_name: str,
    student_question: Optional[str] = None,
    analogy_domain: str = "everyday physical systems",
) -> str:
    """Builds a prompt to simplify a Web & Mobile concept with concrete analogies."""
    question_context = f"Student's Specific Question: \"{student_question}\"" if student_question else "The student requested an intuitive explanation."

    return f"""
CURRICULAR CONCEPT: {concept_name} (in {context.topic}, {context.subject})
STUDENT PROFICIENCY: {context.mastery_level_label}
{question_context}

TASK FOR TUTOR:
1. Explain '{concept_name}' using an intuitive analogy drawn from {analogy_domain}.
2. Relate the analogy back to Web & Mobile mechanics (HTML structure, CSS layout, DOM, Events, Async APIs, or Responsive UI).
3. Include a concise 3-5 line HTML, CSS, or JavaScript snippet illustrating the core concept.
4. Conclude with a quick check-for-understanding question asking the student how they would apply it.
""".strip()


def build_practice_question_prompt(
    context: TutorContext,
    target_concept: str,
    difficulty: str = "Intermediate",
    count: int = 1,
) -> str:
    """Builds a prompt requesting structured JSON practice questions for Web & Mobile concepts."""
    return f"""
You are creating a targeted formative assessment question for Web and Mobile Application Development.

TARGET CONCEPT: {target_concept}
TARGET DIFFICULTY: {difficulty}
STUDENT PROFICIENCY: {context.mastery_level_label}
CONFIRMED MISCONCEPTIONS TO TARGET: {', '.join(context.confirmed_misconceptions) or 'Common Web/Mobile development slips'}

Generate exactly {count} multiple-choice question(s) formatted as strict JSON matching this schema:
{{
  "questions": [
    {{
      "question_id": "PQ-WEB-01",
      "prompt": "Clear problem statement describing an HTML, CSS, JavaScript, DOM, Event, or Form Validation scenario.",
      "sample_code_snippet": "Optional 2-6 lines of HTML/CSS/JS code, or null",
      "options": [
        {{"id": "A", "text": "First option"}},
        {{"id": "B", "text": "Second option"}},
        {{"id": "C", "text": "Third option"}},
        {{"id": "D", "text": "Fourth option"}}
      ],
      "correct_option_id": "B",
      "explanation": "Detailed explanation of why B is correct and why the other options represent common misconceptions.",
      "target_skill": "{target_concept}",
      "difficulty": "{difficulty}"
    }}
  ]
}}

RULES:
- Return ONLY a valid JSON object with the top-level "questions" array. No markdown fences, no explanatory preamble.
- Options must be plausible and target real Web/Mobile development misconceptions.
""".strip()
