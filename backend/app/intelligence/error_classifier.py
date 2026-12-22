"""
Practical Error Classification Module (Web & Mobile Application Development).

Delegates error pattern matching to `ml_models.error_diagnosis.error_diagnoser`
so the backend and ML subsystem share a single rule catalog.
"""

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel

from ml_models.error_diagnosis import (
    ErrorCategory as MLErrorCategory,
    Severity as MLSeverity,
    error_diagnoser,
)


class ErrorCategory(str, Enum):
    """Web and Mobile error categories aligned with `ml_models.error_diagnosis`."""

    HTML_SYNTAX = "html_syntax_error"
    HTML_STRUCTURE = "html_structure_error"
    HTML_ATTRIBUTE = "html_attribute_error"
    HTML_SEMANTICS = "html_semantic_error"
    HTML_ACCESSIBILITY = "html_accessibility_error"

    CSS_SELECTOR = "css_selector_error"
    CSS_PROPERTY = "css_property_error"
    CSS_LAYOUT = "css_layout_error"
    CSS_FLEXBOX = "css_flexbox_error"
    CSS_RESPONSIVE = "css_responsive_error"

    JS_SYNTAX = "javascript_syntax_error"
    JS_RUNTIME = "javascript_runtime_error"
    JS_TYPE = "javascript_type_error"
    JS_UNDEFINED = "javascript_undefined_reference"
    JS_SCOPE = "javascript_scope_error"
    JS_LOGIC = "javascript_logic_error"

    DOM_SELECTOR = "dom_selector_error"
    DOM_MANIPULATION = "dom_manipulation_error"
    EVENT_HANDLING = "event_handling_error"

    ASYNC_JS = "async_javascript_error"
    API_FETCH = "api_fetch_error"

    FORM_VALIDATION = "form_validation_error"
    INPUT_SANITIZATION = "input_sanitization_issue"
    WEB_SECURITY = "web_security_issue"

    BACKEND_HTTP = "backend_http_error"
    SQL_SYNTAX = "sql_syntax_error"
    SQL_CONSTRAINT = "sql_constraint_error"
    DATABASE_CONNECTION = "database_connection_error"
    DATABASE_OPERATION = "database_operation_error"

    MOBILE_UI = "mobile_ui_error"
    MOBILE_NAVIGATION = "mobile_navigation_error"

    LOGICAL = "logical_error"
    UNKNOWN = "unknown_error"


class ErrorSeverity(str, Enum):
    """Severity weighting for cognitive intervention prioritization."""

    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"
    WARNING = "warning"


class ClassifiedError(BaseModel):
    """Structured representation of an evaluated Web & Mobile error signature."""

    category: ErrorCategory
    severity: ErrorSeverity
    rule_code: str = "UNKNOWN"
    concept_id: str = "general"
    title: str
    description: str
    evidence_snippet: Optional[str] = None
    affected_test_input: Optional[str] = None
    suggested_action: str
    is_recurrent: bool = False


_ML_SEVERITY_MAP = {
    MLSeverity.HIGH: ErrorSeverity.CRITICAL,
    MLSeverity.MEDIUM: ErrorSeverity.MAJOR,
    MLSeverity.LOW: ErrorSeverity.MINOR,
}


class PracticalErrorClassifier:
    """
    Backend adapter over `ml_models.error_diagnosis.error_diagnoser`.
    Translates validator/linter output, runtime logs, and test failures into
    structured `ClassifiedError` items without duplicating regex rules.
    """

    @classmethod
    def classify_execution(
        cls,
        code: str = "",
        compile_output: Optional[str] = None,
        stderr: Optional[str] = None,
        test_failures: Optional[List[Dict[str, Any]]] = None,
        technology: str = "auto",
    ) -> List[ClassifiedError]:
        failures_text: List[str] = []
        first_failed_input: Optional[str] = None

        for fail in test_failures or []:
            if isinstance(fail, str):
                failures_text.append(fail)
            elif isinstance(fail, dict):
                if first_failed_input is None and fail.get("input") is not None:
                    first_failed_input = str(fail.get("input"))
                parts = [
                    str(fail[k])
                    for k in ("error", "message", "description", "expected", "actual")
                    if fail.get(k) is not None
                ]
                if parts:
                    failures_text.append(" ".join(parts))

        ml_results = error_diagnoser.diagnose(
            code=code or "",
            compile_output=compile_output or "",
            runtime_output=stderr or "",
            test_failures=failures_text or None,
            technology=technology,
        )

        classified: List[ClassifiedError] = []
        for res in ml_results:
            if res.category in (
                MLErrorCategory.INSUFFICIENT_EVIDENCE,
                MLErrorCategory.POSITIVE_EVIDENCE,
                MLErrorCategory.UNKNOWN,
            ):
                continue

            try:
                cat = ErrorCategory(res.category.value)
            except ValueError:
                cat = ErrorCategory.UNKNOWN

            classified.append(
                ClassifiedError(
                    category=cat,
                    severity=_ML_SEVERITY_MAP.get(res.severity, ErrorSeverity.MAJOR),
                    rule_code=res.error_code,
                    concept_id=res.concept_id,
                    title=res.title,
                    description=res.explanation,
                    evidence_snippet=res.evidence,
                    affected_test_input=first_failed_input,
                    suggested_action=res.suggested_action,
                    is_recurrent=res.occurrence_count >= 2,
                )
            )

        return classified


error_classifier = PracticalErrorClassifier()
