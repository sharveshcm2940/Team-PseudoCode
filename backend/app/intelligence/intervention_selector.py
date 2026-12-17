"""
Adaptive Intervention Selector (Execution Route Helper).

Delegates category prioritization to `ml_models.intervention.intervention_selector`
for Web and Mobile Application Development without duplicating DSA logic.
"""

from typing import Any, Dict, List

from ml_models.intervention import intervention_selector as ml_intervention_selector


class AdaptiveInterventionSelector:
    """Selects recommended scaffolding tier and pedagogical priority for execution routes."""

    @classmethod
    def select_intervention(
        cls,
        consecutive_failures: int,
        p_known: float,
        has_compilation_error: bool,
        has_runtime_error: bool,
        misconceptions: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        top_category = (
            misconceptions[0].get("category")
            if misconceptions and isinstance(misconceptions[0], dict)
            else None
        )
        ml_rec = ml_intervention_selector.select(
            mastery_probability=max(0.0, min(1.0, float(p_known))),
            error_category=top_category,
            repeated_errors=max(0, int(consecutive_failures)),
        )

        if has_compilation_error:
            return {
                "recommended_tier": 1,
                "strategy": "Syntax & Structural Correction",
                "trigger_reason": "Validation or Syntax Failure",
                "message": "Resolve HTML/CSS/JavaScript syntax or structural errors first.",
                "ml_priority": ml_rec.priority,
            }

        critical_misconceptions = [m for m in misconceptions if m.get("severity") == "Critical"]
        if critical_misconceptions:
            return {
                "recommended_tier": 2,
                "strategy": "Targeted Web/Mobile Remediation",
                "trigger_reason": f"Diagnosed {critical_misconceptions[0]['name']}",
                "message": critical_misconceptions[0]["suggested_remedy"],
                "ml_priority": ml_rec.priority,
            }

        if consecutive_failures >= 3:
            return {
                "recommended_tier": 3 if p_known > 0.3 else 4,
                "strategy": "Step-by-Step Blueprint & Skeleton",
                "trigger_reason": "Persistent Impasse (3+ incorrect attempts)",
                "message": ml_rec.reason,
                "ml_priority": ml_rec.priority,
            }

        if consecutive_failures == 2:
            return {
                "recommended_tier": 2,
                "strategy": "Targeted Concept Check",
                "trigger_reason": "Second incorrect attempt",
                "message": "Check selectors, form attributes, CSS Flexbox axes, or event handling logic.",
                "ml_priority": ml_rec.priority,
            }

        return {
            "recommended_tier": 1,
            "strategy": "Reflective Prompting",
            "trigger_reason": "Initial test case discrepancy" if not has_runtime_error else "Runtime discrepancy",
            "message": "Review the expected web behavior and edge cases (empty input, missing elements, validation).",
            "ml_priority": ml_rec.priority,
        }
