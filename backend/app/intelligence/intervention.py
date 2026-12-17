"""
Intervention Selection Engine (Web and Mobile Application Development).

Coordinates adaptive scaffolding decisions based on multidimensional cognitive
evidence and Web/Mobile concept states, while preserving ML/Team 3 boundaries.
"""

from typing import Dict, Optional
from pydantic import BaseModel, Field

from app.intelligence.bkt import SkillType
from app.intelligence.misconceptions import MisconceptionRecord, MisconceptionStatus
from app.intelligence.scaffolding import ScaffoldingLevel


class InterventionDecision(BaseModel):
    """Explainable cognitive intervention decision."""

    selected_level: ScaffoldingLevel
    intervention_type: str
    target_skill: str
    decision_rationale: str
    feature_vector: Dict[str, float] = Field(
        default_factory=dict,
        description="Normalized cognitive context features for adaptive policies",
    )
    suggested_action: str


class AdaptiveInterventionSelector:
    """
    Pedagogical decision policy engine for Web and Mobile Application Development.
    """

    @classmethod
    def select_intervention(
        cls,
        skill_mastery: Dict[str, float],
        misconception_history: Dict[str, MisconceptionRecord],
        activity_attempt_count: int,
        current_scaffolding_level: int,
        independent_success_ratio: float,
        last_intervention_successful: Optional[bool] = None,
        has_compilation_error: bool = False,
        target_concept_id: Optional[str] = None,
    ) -> InterventionDecision:
        """Determines the optimal scaffolding level and intervention strategy."""
        avg_mastery = sum(skill_mastery.values()) / len(skill_mastery) if skill_mastery else 0.20
        dom_mastery = skill_mastery.get(SkillType.DOM_MANIPULATION.value, 0.20)
        event_mastery = skill_mastery.get(SkillType.EVENT_HANDLING.value, 0.20)

        confirmed_misconceptions = [
            m for m in misconception_history.values()
            if m.status == MisconceptionStatus.CONFIRMED
        ]

        feature_vector = {
            "avg_mastery": round(avg_mastery, 3),
            "dom_mastery": round(dom_mastery, 3),
            "event_mastery": round(event_mastery, 3),
            "attempt_count": float(activity_attempt_count),
            "scaffolding_level": float(current_scaffolding_level),
            "independent_ratio": round(independent_success_ratio, 3),
            "confirmed_misc_count": float(len(confirmed_misconceptions)),
        }

        default_concept = target_concept_id or SkillType.HTML_FORMS.value

        # Rule 1: First Attempt -> Encourage Independent Problem-Solving (L0)
        if activity_attempt_count <= 1 and not has_compilation_error:
            return InterventionDecision(
                selected_level=ScaffoldingLevel.L0_INDEPENDENT,
                intervention_type="independent_challenge",
                target_skill=default_concept,
                decision_rationale="Initial attempt. Preserve unassisted problem-solving to evaluate independent mastery.",
                feature_vector=feature_vector,
                suggested_action="Attempt the Web/Mobile task independently before requesting hints.",
            )

        # Rule 2: Syntax / Validation Block -> Targeted Hint (L2)
        if has_compilation_error:
            return InterventionDecision(
                selected_level=ScaffoldingLevel.L2_TARGETED_HINT,
                intervention_type="syntax_remediation",
                target_skill=target_concept_id or SkillType.JS_VARIABLES_FUNCTIONS.value,
                decision_rationale="Syntax or structural validation failure blocks evaluation. Deliver targeted L2 hint.",
                feature_vector=feature_vector,
                suggested_action="Inspect the validator/syntax error message, tag nesting, braces, and selectors.",
            )

        # Rule 3: Confirmed Misconception -> Escalate to L3/L4 based on prior efficacy
        if confirmed_misconceptions:
            most_severe = confirmed_misconceptions[0]
            concept = (
                most_severe.concept_id
                if getattr(most_severe, "concept_id", "general") != "general"
                else default_concept
            )
            if last_intervention_successful is False and activity_attempt_count >= 3:
                return InterventionDecision(
                    selected_level=ScaffoldingLevel.L4_PARTIAL_IMPL,
                    intervention_type="skeleton_remediation",
                    target_skill=concept,
                    decision_rationale=(
                        f"Persistent confirmed misconception '{most_severe.name}' observed across multiple attempts "
                        "and prior hint was unsuccessful. Escalating to L4 Partial Implementation skeleton."
                    ),
                    feature_vector=feature_vector,
                    suggested_action=most_severe.suggested_remedy,
                )

            target_level = (
                ScaffoldingLevel.L3_ALGORITHM_GUIDE
                if activity_attempt_count >= 2
                else ScaffoldingLevel.L2_TARGETED_HINT
            )
            return InterventionDecision(
                selected_level=target_level,
                intervention_type="targeted_misconception_remediation",
                target_skill=concept,
                decision_rationale=(
                    f"Confirmed cognitive pattern '{most_severe.name}' detected with corroborating evidence. "
                    f"Serving {target_level.name} to guide correction."
                ),
                feature_vector=feature_vector,
                suggested_action=most_severe.suggested_remedy,
            )

        # Rule 4: High Mastery Learner with Mistake -> Gentle Conceptual Prompt (L1)
        if avg_mastery >= 0.70:
            return InterventionDecision(
                selected_level=ScaffoldingLevel.L1_CONCEPTUAL_PROMPT,
                intervention_type="socratic_reflection",
                target_skill=default_concept,
                decision_rationale="High learner mastery belief. Deliver gentle L1 Socratic prompt to stimulate self-repair.",
                feature_vector=feature_vector,
                suggested_action="Review semantic structure, layout axes, or event/state edge cases.",
            )

        # Rule 5: Low Mastery Learner with Repeated Impasse -> L5 Worked Solution
        if avg_mastery < 0.40 and activity_attempt_count >= 4 and last_intervention_successful is False:
            return InterventionDecision(
                selected_level=ScaffoldingLevel.L5_WORKED_SOLUTION,
                intervention_type="worked_example_demonstration",
                target_skill=default_concept,
                decision_rationale="Persistent impasse after 4+ failed attempts at low mastery. Present L5 Worked Solution.",
                feature_vector=feature_vector,
                suggested_action="Study the complete reference HTML/CSS/JS solution and trace each step.",
            )

        # Rule 6: Default Escalation by Attempt Count
        if activity_attempt_count == 2:
            return InterventionDecision(
                selected_level=ScaffoldingLevel.L2_TARGETED_HINT,
                intervention_type="boundary_hint",
                target_skill=default_concept,
                decision_rationale="Second attempt failure. Deliver targeted L2 hint on common web edge cases.",
                feature_vector=feature_vector,
                suggested_action="Check selectors, required attributes, Flexbox alignment, or event.preventDefault().",
            )

        return InterventionDecision(
            selected_level=ScaffoldingLevel.L3_ALGORITHM_GUIDE,
            intervention_type="step_by_step_blueprint",
            target_skill=default_concept,
            decision_rationale="Multiple attempt failures. Deliver step-by-step Web/Mobile blueprint.",
            feature_vector=feature_vector,
            suggested_action="Walk through the structural and event-handling steps sequentially.",
        )


intervention_selector = AdaptiveInterventionSelector()
