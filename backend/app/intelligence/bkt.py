"""
Bayesian Knowledge Tracing (BKT) Backend Adapter Module.

Preserves backend Pydantic interfaces (`SkillType`, `SkillParameters`, `BKTUpdateResult`,
`BayesianKnowledgeTracer`) while delegating BKT probability math and Web & Mobile
concept priors directly to `ml_models.bkt` and `ml_models.course_topics`.
"""

from enum import Enum
from typing import Dict, Optional, Union
from pydantic import BaseModel, Field

from ml_models.adapters import (
    skill_parameters_from_backend_dict,
    to_backend_bkt_update_dict,
)
from ml_models.bkt import (
    BayesianKnowledgeTracer as MLBayesianKnowledgeTracer,
    DEFAULT_CONCEPT_PARAMETERS,
)


class SkillType(str, Enum):
    """Web and Mobile Application Development MVP concepts aligned with `ml_models.course_topics`."""

    HTML_FORMS = "html_forms"
    CSS_FLEXBOX = "css_flexbox"
    JS_VARIABLES_FUNCTIONS = "js_variables_functions"
    DOM_MANIPULATION = "dom_manipulation"
    EVENT_HANDLING = "event_handling"
    FORM_VALIDATION = "form_validation"


class SkillParameters(BaseModel):
    """BKT parameters for a distinct concept."""

    p_init: float = Field(default=0.20, ge=0.0, le=1.0, description="P(L_0) Initial prior mastery belief")
    p_transit: float = Field(default=0.15, ge=0.0, le=1.0, description="P(T) Learning transition probability")
    p_guess: float = Field(default=0.15, ge=0.0, le=1.0, description="P(G) Probability of guessing correctly without mastery")
    p_slip: float = Field(default=0.10, ge=0.0, le=1.0, description="P(S) Probability of error despite mastery")
    mastery_threshold: float = Field(default=0.85, ge=0.5, le=1.0, description="Mastery threshold")


def _build_default_backend_params() -> Dict[SkillType, SkillParameters]:
    defaults: Dict[SkillType, SkillParameters] = {}
    for skill in SkillType:
        ml_params = DEFAULT_CONCEPT_PARAMETERS.get(skill.value)
        if ml_params is not None:
            defaults[skill] = SkillParameters(
                p_init=ml_params.p_init,
                p_transit=ml_params.p_learn,
                p_guess=ml_params.p_guess,
                p_slip=ml_params.p_slip,
                mastery_threshold=ml_params.mastery_threshold,
            )
        else:
            defaults[skill] = SkillParameters()
    return defaults


DEFAULT_SKILL_PARAMETERS: Dict[SkillType, SkillParameters] = _build_default_backend_params()


class BKTUpdateResult(BaseModel):
    """Result of a Bayesian Knowledge Tracing posterior update."""

    skill_name: str
    is_correct: bool
    prior_p_known: float
    posterior_p_known: float
    next_prior_p_known: float
    mastery_percentage: float
    is_mastered: bool
    evidence_weight: float


class BayesianKnowledgeTracer:
    """
    Backend adapter over `ml_models.bkt.BayesianKnowledgeTracer`.
    All BKT math is executed by the ML package with zero duplicated equations.
    """

    def __init__(self, skill_parameters: Optional[Dict[SkillType, SkillParameters]] = None):
        self.skill_params = skill_parameters or DEFAULT_SKILL_PARAMETERS

    def get_skill_params(self, skill: Union[SkillType, str]) -> SkillParameters:
        """Retrieves parameters for a given concept or returns safe defaults."""
        if isinstance(skill, SkillType):
            return self.skill_params.get(skill, SkillParameters())
        try:
            return self.skill_params.get(SkillType(skill), SkillParameters())
        except ValueError:
            ml_params = DEFAULT_CONCEPT_PARAMETERS.get(str(skill))
            if ml_params is not None:
                return SkillParameters(
                    p_init=ml_params.p_init,
                    p_transit=ml_params.p_learn,
                    p_guess=ml_params.p_guess,
                    p_slip=ml_params.p_slip,
                    mastery_threshold=ml_params.mastery_threshold,
                )
            return SkillParameters()

    def update_skill(
        self,
        skill: Union[SkillType, str],
        current_p_known: float,
        is_correct: bool,
        custom_params: Optional[SkillParameters] = None,
    ) -> BKTUpdateResult:
        """Executes a single BKT observation update step via `ml_models.bkt`."""
        concept_id = skill.value if isinstance(skill, SkillType) else str(skill)
        params = custom_params or self.get_skill_params(skill)

        ml_params = skill_parameters_from_backend_dict(
            {
                "p_init": max(0.001, min(0.999, float(current_p_known))),
                "p_transit": params.p_transit,
                "p_guess": params.p_guess,
                "p_slip": params.p_slip,
                "mastery_threshold": params.mastery_threshold,
            }
        )
        tracer = MLBayesianKnowledgeTracer(
            concept_parameters={concept_id: ml_params},
            allow_unknown_concepts=True,
        )
        ml_result = tracer.update_concept(concept_id, is_correct)
        return BKTUpdateResult(**to_backend_bkt_update_dict(ml_result))

    def update_multi_skill(
        self,
        current_skills: Dict[Union[SkillType, str], float],
        evidence: Dict[Union[SkillType, str], bool],
    ) -> Dict[str, BKTUpdateResult]:
        """Updates multiple fine-grained concepts independently."""
        results: Dict[str, BKTUpdateResult] = {}
        for skill, is_correct in evidence.items():
            key = skill.value if isinstance(skill, SkillType) else str(skill)
            prior = current_skills.get(skill, self.get_skill_params(skill).p_init)
            results[key] = self.update_skill(skill, prior, is_correct)
        return results


# Global singleton instance
bkt_engine = BayesianKnowledgeTracer()
