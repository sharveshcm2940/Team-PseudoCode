"""
Learning Priority Handoff & Adaptive Priority Selection
IITPals - Web and Mobile Application Development

Boundary Notice:
Team 3 owns actual teaching interventions, explanations, hints, and lessons.
The ML subsystem does NOT generate lessons, explanations, or full teaching
plans, and does NOT duplicate the backend's 6-tier scaffolding selector.

Instead, this module provides:
1. `LearningPriorityPlanner`: Produces structured diagnostic priorities and
   next-learning focuses for Team 3 from `ConceptDiagnosticOutput`s.
2. `InterventionSelector`: Retained lightweight priority/category helper
   adapted to Web and Mobile Application Development error categories.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, Iterable, List, Optional

from ml_models.course_topics import COURSE_TAXONOMY
from ml_models.schemas import (
    ConceptDiagnosticOutput,
    DiagnosisState,
    LearningPriorityRecommendation,
)


class InterventionType(str, Enum):
    HINT = "hint"
    EXPLANATION = "explanation"
    VISUALIZATION = "visualization"
    WORKED_EXAMPLE = "worked_example"
    PRACTICE = "practice"


@dataclass
class InterventionResult:
    intervention: InterventionType
    reason: str
    priority: str
    mastery_percentage: float


class LearningPriorityPlanner:
    """
    Translates ML diagnostic outputs into structured learning priorities for
    Team 3 without generating teaching content or full lesson plans.
    """

    _PRIORITY_ORDER: Dict[str, int] = {
        "critical": 0,
        "high": 1,
        "medium": 2,
        "low": 3,
    }

    _FOCUS_BY_STATE: Dict[DiagnosisState, str] = {
        DiagnosisState.POSSIBLE_MISCONCEPTION: "Targeted conceptual contrast and misconception check",
        DiagnosisState.KNOWLEDGE_GAP: "Core concept foundations and prerequisite reinforcement",
        DiagnosisState.RECURRING_ERROR: "Targeted debugging and error-pattern correction",
        DiagnosisState.DEVELOPING: "Independent unassisted practice across varied tasks",
        DiagnosisState.INSUFFICIENT_EVIDENCE: "Diagnostic evidence gathering on core concept tasks",
        DiagnosisState.STRONG: "Transfer practice or progression to dependent concepts",
    }

    def recommend_priorities(
        self,
        diagnostics: Iterable[ConceptDiagnosticOutput],
        include_strong: bool = False,
    ) -> List[LearningPriorityRecommendation]:
        """
        Rank concepts requiring attention for Team 3 consumption.
        """
        recommendations: List[LearningPriorityRecommendation] = []

        for diag in diagnostics:
            if diag.diagnosis_state == DiagnosisState.STRONG and not include_strong:
                continue

            concept_meta = COURSE_TAXONOMY.get(diag.concept_id)
            concept_name = concept_meta.display_name if concept_meta else diag.concept_id

            priority = self._determine_priority(diag)
            reassessment_needed = diag.diagnosis_state in (
                DiagnosisState.KNOWLEDGE_GAP,
                DiagnosisState.RECURRING_ERROR,
                DiagnosisState.POSSIBLE_MISCONCEPTION,
                DiagnosisState.INSUFFICIENT_EVIDENCE,
            ) or (
                diag.diagnosis_state == DiagnosisState.DEVELOPING
                and diag.mastery_status != "mastered"
            )

            focus = self._suggest_learning_focus(diag)

            recommendations.append(
                LearningPriorityRecommendation(
                    concept_id=diag.concept_id,
                    concept_name=concept_name,
                    priority=priority,  # type: ignore[arg-type]
                    reason=diag.reason,
                    supporting_evidence_ids=list(diag.supporting_evidence_ids),
                    suggested_learning_focus=focus,
                    reassessment_needed=reassessment_needed,
                    diagnosis_state=diag.diagnosis_state,
                    mastery_estimate=diag.mastery_estimate,
                    confidence=diag.confidence,
                )
            )

        recommendations.sort(
            key=lambda rec: (
                self._PRIORITY_ORDER.get(rec.priority, 99),
                rec.mastery_estimate,
                rec.concept_id,
            )
        )
        return recommendations

    @staticmethod
    def _determine_priority(diag: ConceptDiagnosticOutput) -> str:
        if diag.diagnosis_state == DiagnosisState.POSSIBLE_MISCONCEPTION:
            return "critical"
        if diag.diagnosis_state in (
            DiagnosisState.KNOWLEDGE_GAP,
            DiagnosisState.RECURRING_ERROR,
        ):
            return "high"
        if diag.diagnosis_state == DiagnosisState.DEVELOPING:
            return "medium"
        return "low"

    def _suggest_learning_focus(self, diag: ConceptDiagnosticOutput) -> str:
        base_focus = self._FOCUS_BY_STATE[diag.diagnosis_state]
        if diag.prerequisite_gaps:
            return f"{base_focus}; review prerequisite(s): {', '.join(diag.prerequisite_gaps)}"
        if diag.error_category:
            return f"{base_focus} (error focus: {diag.error_category})"
        return base_focus


class InterventionSelector:
    """
    Lightweight Web & Mobile priority helper retained for backward compatibility.
    Does NOT generate full explanations or lessons.
    """

    VISUAL_CATEGORIES = {
        "css_flexbox_error",
        "css_layout_error",
        "css_responsive_error",
        "dom_manipulation_error",
        "dom_selector_error",
        "mobile_ui_error",
    }

    CONCEPTUAL_CATEGORIES = {
        "javascript_scope_error",
        "async_javascript_error",
        "event_handling_error",
        "web_security_issue",
        "input_sanitization_issue",
        "form_validation_error",
        "backend_http_error",
    }

    TARGETED_HINT_CATEGORIES = {
        "html_syntax_error",
        "html_structure_error",
        "html_attribute_error",
        "html_semantic_error",
        "html_accessibility_error",
        "css_selector_error",
        "css_property_error",
        "javascript_syntax_error",
        "javascript_runtime_error",
        "javascript_type_error",
        "javascript_undefined_reference",
        "javascript_logic_error",
        "api_fetch_error",
        "sql_syntax_error",
        "sql_constraint_error",
        "database_connection_error",
        "database_operation_error",
        "mobile_navigation_error",
        "logical",
        "logical_error",
    }

    def select(
        self,
        mastery_probability: float,
        error_category: Optional[str] = None,
        repeated_errors: int = 0,
    ) -> InterventionResult:
        """
        Determine a recommended priority signal and intervention modality for
        Web and Mobile Application Development.
        """
        if isinstance(mastery_probability, bool) or not isinstance(
            mastery_probability, (int, float)
        ):
            raise TypeError("mastery_probability must be a number")

        if not 0.0 <= mastery_probability <= 1.0:
            raise ValueError("mastery_probability must be between 0.0 and 1.0")

        if error_category is not None and not isinstance(error_category, str):
            raise TypeError("error_category must be a string or None")

        if not isinstance(repeated_errors, int) or isinstance(repeated_errors, bool):
            raise TypeError("repeated_errors must be an integer")

        if repeated_errors < 0:
            raise ValueError("repeated_errors cannot be negative")

        mastery_percentage = round(mastery_probability * 100, 2)
        category = (error_category or "").strip().lower()

        if repeated_errors >= 3:
            return InterventionResult(
                intervention=InterventionType.WORKED_EXAMPLE,
                reason="Repeated errors detected. Structured worked-example priority flagged for Team 3.",
                priority="high",
                mastery_percentage=mastery_percentage,
            )

        if category in self.VISUAL_CATEGORIES:
            return InterventionResult(
                intervention=InterventionType.VISUALIZATION,
                reason="Layout/DOM visual state focus recommended for this error category.",
                priority="high",
                mastery_percentage=mastery_percentage,
            )

        if category in self.CONCEPTUAL_CATEGORIES:
            return InterventionResult(
                intervention=InterventionType.EXPLANATION,
                reason="Conceptual clarification priority flagged for this error category.",
                priority="high",
                mastery_percentage=mastery_percentage,
            )

        if category in self.TARGETED_HINT_CATEGORIES:
            return InterventionResult(
                intervention=InterventionType.HINT,
                reason="Targeted hint priority flagged to guide error resolution.",
                priority="medium",
                mastery_percentage=mastery_percentage,
            )

        if mastery_probability < 0.40:
            return InterventionResult(
                intervention=InterventionType.EXPLANATION,
                reason="Low estimated mastery detected. Prioritize foundational concept review.",
                priority="high",
                mastery_percentage=mastery_percentage,
            )

        if mastery_probability < 0.70:
            return InterventionResult(
                intervention=InterventionType.WORKED_EXAMPLE,
                reason="Developing mastery. Prioritize guided walkthroughs before independent reassessment.",
                priority="medium",
                mastery_percentage=mastery_percentage,
            )

        if mastery_probability < 0.85:
            return InterventionResult(
                intervention=InterventionType.PRACTICE,
                reason="Progressing mastery. Prioritize independent practice across varied tasks.",
                priority="medium",
                mastery_percentage=mastery_percentage,
            )

        return InterventionResult(
            intervention=InterventionType.PRACTICE,
            reason="Strong mastery detected. Prioritize transfer/extension tasks.",
            priority="low",
            mastery_percentage=mastery_percentage,
        )


learning_priority_planner = LearningPriorityPlanner()
intervention_selector = InterventionSelector()

__all__ = [
    "InterventionResult",
    "InterventionSelector",
    "InterventionType",
    "LearningPriorityPlanner",
    "intervention_selector",
    "learning_priority_planner",
]
