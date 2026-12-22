"""
Web and Mobile Application Development Misconception & Error Rules Catalog.

Adapts the authoritative diagnostic rules from `ml_models.error_diagnosis.WEB_DIAGNOSTIC_RULES`
into `MisconceptionRule` instances used by `MisconceptionEngine` so backend routes do not
maintain a duplicate or conflicting rule catalog.
"""

from typing import List

from app.intelligence.misconception_engine import MisconceptionRule
from ml_models.error_diagnosis import WEB_DIAGNOSTIC_RULES


_SEVERITY_MAP = {
    "high": "Critical",
    "medium": "Warning",
    "low": "LogicError",
}


def get_default_web_rules() -> List[MisconceptionRule]:
    """Build backend MisconceptionRule objects from ML WEB_DIAGNOSTIC_RULES."""
    rules: List[MisconceptionRule] = []
    for diag_rule in WEB_DIAGNOSTIC_RULES:
        combined_code_pattern = (
            "|".join(f"(?:{p})" for p in diag_rule.code_patterns)
            if diag_rule.code_patterns
            else None
        )
        combined_output_pattern = (
            "|".join(f"(?:{p})" for p in diag_rule.output_patterns)
            if diag_rule.output_patterns
            else None
        )
        rules.append(
            MisconceptionRule(
                rule_code=diag_rule.error_code,
                name=diag_rule.title,
                severity=_SEVERITY_MAP.get(diag_rule.severity.value, "Warning"),
                explanation=diag_rule.explanation,
                suggested_remedy=diag_rule.suggested_action,
                matcher_pattern=combined_code_pattern,
                runtime_keyword=None,
                output_pattern=combined_output_pattern,
                concept_id=diag_rule.concept_id,
                category=diag_rule.category.value,
            )
        )
    return rules


__all__ = ["get_default_web_rules"]
