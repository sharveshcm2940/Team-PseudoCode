"""
Misconception Engine.
Domain-agnostic cognitive diagnosis architecture.
Executes declarative rule evaluation over student code, validator output, and error logs.
"""

import re
from typing import Any, Dict, List, Optional


class MisconceptionRule:
    """Represents a discrete pedagogical error or misconception rule."""

    def __init__(
        self,
        rule_code: str,
        name: str,
        severity: str,
        explanation: str,
        suggested_remedy: str,
        matcher_pattern: Optional[str] = None,
        runtime_keyword: Optional[str] = None,
        output_pattern: Optional[str] = None,
        concept_id: str = "general",
        category: str = "unknown_error",
    ):
        self.rule_code = rule_code
        self.name = name
        self.severity = severity  # Critical, Warning, LogicError
        self.explanation = explanation
        self.suggested_remedy = suggested_remedy
        self.matcher_pattern = matcher_pattern
        self.runtime_keyword = runtime_keyword
        self.output_pattern = output_pattern
        self.concept_id = concept_id
        self.category = category

    def evaluate(self, code: str, error_text: str = "") -> bool:
        """Evaluates whether this misconception/error signature is present."""
        if self.runtime_keyword and self.runtime_keyword.lower() in error_text.lower():
            return True

        if self.output_pattern and error_text:
            try:
                if re.search(self.output_pattern, error_text, re.IGNORECASE | re.DOTALL):
                    return True
            except re.error:
                pass

        if self.matcher_pattern and code:
            try:
                if re.search(self.matcher_pattern, code, re.IGNORECASE | re.DOTALL):
                    return True
            except re.error:
                pass

        return False


class MisconceptionEngine:
    """Executes cognitive rules to diagnose student conceptual hurdles."""

    def __init__(self, rules: Optional[List[MisconceptionRule]] = None):
        self.rules: List[MisconceptionRule] = rules or []

    def register_rule(self, rule: MisconceptionRule) -> None:
        """Registers a new diagnostic rule."""
        self.rules.append(rule)

    def diagnose(
        self,
        code: str,
        compiler_error: str = "",
        runtime_error: str = "",
    ) -> List[Dict[str, Any]]:
        """Diagnoses all active rule signatures present in the student submission."""
        combined_error = f"{compiler_error} {runtime_error}".strip()
        diagnosed: List[Dict[str, Any]] = []

        for rule in self.rules:
            if rule.evaluate(code, combined_error):
                diagnosed.append(
                    {
                        "rule_code": rule.rule_code,
                        "name": rule.name,
                        "severity": rule.severity,
                        "concept_id": rule.concept_id,
                        "category": rule.category,
                        "explanation": rule.explanation,
                        "suggested_remedy": rule.suggested_remedy,
                    }
                )

        return diagnosed
