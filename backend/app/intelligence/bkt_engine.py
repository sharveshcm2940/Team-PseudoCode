"""
Bayesian Knowledge Tracing (BKT) Engine Compatibility Wrapper.

Delegates BKT probability calculations to `ml_models.bkt.BayesianKnowledgeTracer`
and `ml_models.adapters.to_backend_bkt_update_dict` to avoid duplicating BKT math.
"""

from typing import Any, Dict

from ml_models.adapters import to_backend_bkt_update_dict
from ml_models.bkt import BayesianKnowledgeTracer as MLBayesianKnowledgeTracer, SkillParameters


class BKTEngine:
    """
    Domain-agnostic Bayesian Knowledge Tracing compatibility interface
    used by `app.crud.crud_skill_state`.
    """

    DEFAULT_P_INIT = 0.20
    DEFAULT_P_TRANSIT = 0.15
    DEFAULT_P_GUESS = 0.15
    DEFAULT_P_SLIP = 0.10
    MASTERY_THRESHOLD = 0.85

    @classmethod
    def update_knowledge_state(
        cls,
        prior_p_known: float,
        is_correct: bool,
        p_transit: float = DEFAULT_P_TRANSIT,
        p_guess: float = DEFAULT_P_GUESS,
        p_slip: float = DEFAULT_P_SLIP,
    ) -> Dict[str, Any]:
        """Update knowledge probability via `ml_models.bkt`."""
        p_l = max(0.001, min(0.999, float(prior_p_known)))
        params = SkillParameters(
            p_init=p_l,
            p_learn=float(p_transit),
            p_guess=float(p_guess),
            p_slip=float(p_slip),
            mastery_threshold=cls.MASTERY_THRESHOLD,
        )
        tracer = MLBayesianKnowledgeTracer(
            concept_parameters={"_concept": params},
            allow_unknown_concepts=True,
        )
        ml_result = tracer.update_concept("_concept", bool(is_correct))
        converted = to_backend_bkt_update_dict(ml_result)
        return {
            "prior_p_known": converted["prior_p_known"],
            "posterior_p_known": converted["posterior_p_known"],
            "next_prior_p_known": converted["next_prior_p_known"],
            "mastery_percentage": converted["mastery_percentage"],
            "is_mastered": converted["is_mastered"],
        }
