"""
Bayesian Knowledge Tracing (BKT)
IITPals - Web and Mobile Application Development

Purpose:
Estimate a learner's latent mastery of individual Web & Mobile Application
Development concepts using standard Corbett & Anderson (1995) BKT equations,
while keeping estimated mastery strictly distinct from raw assessment scores.

Note on Parameter Calibration:
Default per-concept parameters are initial heuristic priors derived from the
proposed concept taxonomy. No labelled historical learner dataset is currently
available in this repository; therefore, these defaults are NOT empirically
calibrated.
"""

from dataclasses import asdict, dataclass, field
import math
from typing import Any, Dict, Iterable, List, Optional, Union

from ml_models.course_topics import COURSE_TAXONOMY, CourseConcept, MVP_CONCEPT_IDS


DEFAULT_LEARNER_ID = "default_learner"


def _validate_unit_float(value: Any, name: str, minimum: float = 0.0, maximum: float = 1.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number")
    numeric = float(value)
    if math.isnan(numeric) or math.isinf(numeric):
        raise ValueError(f"{name} must be a finite number")
    if not minimum <= numeric <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return numeric


def _normalize_concept_id(concept_id: Any) -> str:
    if hasattr(concept_id, "value") and isinstance(getattr(concept_id, "value"), str):
        concept_id = concept_id.value
    if not isinstance(concept_id, str) or not concept_id.strip():
        raise ValueError("concept_id must be a non-empty string")
    return concept_id.strip()


@dataclass(frozen=True)
class SkillParameters:
    """
    Parameters used by Bayesian Knowledge Tracing for a single concept.

    p_init: Initial probability P(L_0) that the learner knows the concept.
    p_learn: Learning transition probability P(T) after an opportunity.
    p_guess: Probability P(G) of answering correctly without mastery.
    p_slip: Probability P(S) of answering incorrectly despite mastery.
    mastery_threshold: Probability threshold required to mark concept mastered.
    is_calibrated: Explicitly indicates whether parameters came from empirical
        calibration (False for heuristic defaults).
    """

    p_init: float = 0.20
    p_learn: float = 0.15
    p_guess: float = 0.15
    p_slip: float = 0.10
    mastery_threshold: float = 0.85
    is_calibrated: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "p_init", _validate_unit_float(self.p_init, "p_init"))
        object.__setattr__(self, "p_learn", _validate_unit_float(self.p_learn, "p_learn"))
        object.__setattr__(self, "p_guess", _validate_unit_float(self.p_guess, "p_guess"))
        object.__setattr__(self, "p_slip", _validate_unit_float(self.p_slip, "p_slip"))
        object.__setattr__(
            self,
            "mastery_threshold",
            _validate_unit_float(self.mastery_threshold, "mastery_threshold", 0.5, 1.0),
        )

    @property
    def p_transit(self) -> float:
        """Compatibility alias matching backend `app/intelligence/bkt.py` naming."""
        return self.p_learn

    def to_dict(self) -> Dict[str, Any]:
        return {
            "p_init": self.p_init,
            "p_learn": self.p_learn,
            "p_guess": self.p_guess,
            "p_slip": self.p_slip,
            "mastery_threshold": self.mastery_threshold,
            "is_calibrated": self.is_calibrated,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SkillParameters":
        p_learn = data.get("p_learn", data.get("p_transit", 0.15))
        return cls(
            p_init=data.get("p_init", 0.20),
            p_learn=p_learn,
            p_guess=data.get("p_guess", 0.15),
            p_slip=data.get("p_slip", 0.10),
            mastery_threshold=data.get("mastery_threshold", 0.85),
            is_calibrated=bool(data.get("is_calibrated", False)),
        )


def build_default_concept_parameters(
    concepts: Optional[Iterable[CourseConcept]] = None,
) -> Dict[str, SkillParameters]:
    """Build per-concept heuristic BKT parameter defaults from the course taxonomy."""
    items = list(concepts) if concepts is not None else COURSE_TAXONOMY.list_concepts()
    return {
        concept.concept_id: SkillParameters(
            p_init=concept.default_p_init,
            p_learn=concept.default_p_learn,
            p_guess=concept.default_p_guess,
            p_slip=concept.default_p_slip,
            mastery_threshold=concept.mastery_threshold,
            is_calibrated=False,
        )
        for concept in items
    }


DEFAULT_CONCEPT_PARAMETERS: Dict[str, SkillParameters] = build_default_concept_parameters()


@dataclass
class BKTResult:
    """Result of a single BKT evidence update step."""

    concept_id: str
    learner_id: str
    is_correct: bool
    prior_probability: float
    posterior_probability: float
    updated_probability: float
    estimated_mastery: float
    mastery_percentage: float
    is_mastered: bool
    mastery_status: str
    evidence_count: int
    correct_count: int
    incorrect_count: int
    raw_accuracy: float
    was_assisted: bool = False
    is_calibrated: bool = False

    @property
    def skill_name(self) -> str:
        """Compatibility alias for callers expecting `skill_name`."""
        return self.concept_id

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class LearnerConceptState:
    """Independent latent mastery and evidence counters for one learner-concept pair."""

    learner_id: str
    concept_id: str
    estimated_mastery: float
    last_posterior: float
    evidence_count: int = 0
    correct_count: int = 0
    incorrect_count: int = 0
    independent_evidence_count: int = 0
    assisted_evidence_count: int = 0
    is_mastered: bool = False
    history: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def raw_accuracy(self) -> Optional[float]:
        """Raw correctness ratio; kept explicitly distinct from BKT mastery."""
        if self.evidence_count == 0:
            return None
        return round(self.correct_count / self.evidence_count, 4)

    @property
    def mastery_status(self) -> str:
        if self.evidence_count == 0:
            return "not_started"
        return "mastered" if self.is_mastered else "in_progress"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "learner_id": self.learner_id,
            "concept_id": self.concept_id,
            "estimated_mastery": self.estimated_mastery,
            "last_posterior": self.last_posterior,
            "evidence_count": self.evidence_count,
            "correct_count": self.correct_count,
            "incorrect_count": self.incorrect_count,
            "independent_evidence_count": self.independent_evidence_count,
            "assisted_evidence_count": self.assisted_evidence_count,
            "raw_accuracy": self.raw_accuracy,
            "is_mastered": self.is_mastered,
            "mastery_status": self.mastery_status,
            "history": list(self.history),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LearnerConceptState":
        return cls(
            learner_id=str(data["learner_id"]),
            concept_id=str(data["concept_id"]),
            estimated_mastery=float(data["estimated_mastery"]),
            last_posterior=float(data.get("last_posterior", data["estimated_mastery"])),
            evidence_count=int(data.get("evidence_count", 0)),
            correct_count=int(data.get("correct_count", 0)),
            incorrect_count=int(data.get("incorrect_count", 0)),
            independent_evidence_count=int(data.get("independent_evidence_count", 0)),
            assisted_evidence_count=int(data.get("assisted_evidence_count", 0)),
            is_mastered=bool(data.get("is_mastered", False)),
            history=list(data.get("history", [])),
        )


class BayesianKnowledgeTracer:
    """
    Database-independent Bayesian Knowledge Tracing engine for Web and Mobile
    Application Development concepts.
    """

    EPSILON = 1e-9

    def __init__(
        self,
        concept_parameters: Optional[Dict[Union[str, Any], SkillParameters]] = None,
        allow_unknown_concepts: bool = False,
        default_parameters: Optional[SkillParameters] = None,
    ):
        if concept_parameters is not None:
            self.concept_parameters: Dict[str, SkillParameters] = {
                _normalize_concept_id(k): v for k, v in concept_parameters.items()
            }
        else:
            self.concept_parameters = build_default_concept_parameters()

        self.allow_unknown_concepts = bool(allow_unknown_concepts)
        self.default_parameters = default_parameters or SkillParameters()

        # Mapping: learner_id -> concept_id -> LearnerConceptState
        self._states: Dict[str, Dict[str, LearnerConceptState]] = {}
        self._ensure_learner(DEFAULT_LEARNER_ID)

    @property
    def skill_parameters(self) -> Dict[str, SkillParameters]:
        """Compatibility alias for `concept_parameters`."""
        return self.concept_parameters

    def _ensure_learner(self, learner_id: str) -> Dict[str, LearnerConceptState]:
        if not isinstance(learner_id, str) or not learner_id.strip():
            raise ValueError("learner_id must be a non-empty string")
        key = learner_id.strip()
        if key not in self._states:
            self._states[key] = {
                cid: self._initial_state(key, cid, params)
                for cid, params in self.concept_parameters.items()
            }
        return self._states[key]

    @staticmethod
    def _initial_state(
        learner_id: str, concept_id: str, params: SkillParameters
    ) -> LearnerConceptState:
        return LearnerConceptState(
            learner_id=learner_id,
            concept_id=concept_id,
            estimated_mastery=params.p_init,
            last_posterior=params.p_init,
            is_mastered=params.p_init >= params.mastery_threshold,
        )

    def register_concept(
        self,
        concept_id: str,
        parameters: Optional[SkillParameters] = None,
    ) -> None:
        """Register or update parameters for a concept ID."""
        cid = _normalize_concept_id(concept_id)
        params = parameters or self.default_parameters
        self.concept_parameters[cid] = params
        for lid, learner_states in self._states.items():
            if cid not in learner_states:
                learner_states[cid] = self._initial_state(lid, cid, params)

    def _resolve_params(self, concept_id: str) -> SkillParameters:
        cid = _normalize_concept_id(concept_id)
        if cid in self.concept_parameters:
            return self.concept_parameters[cid]
        if self.allow_unknown_concepts:
            self.register_concept(cid, self.default_parameters)
            return self.concept_parameters[cid]
        raise ValueError(f"No BKT parameters configured for concept '{cid}'")

    def _get_or_init_state(
        self, learner_id: str, concept_id: str
    ) -> LearnerConceptState:
        cid = _normalize_concept_id(concept_id)
        params = self._resolve_params(cid)
        learner_states = self._ensure_learner(learner_id)
        if cid not in learner_states:
            learner_states[cid] = self._initial_state(learner_id, cid, params)
        return learner_states[cid]

    def get_mastery(
        self,
        concept_id: Union[str, Any],
        learner_id: str = DEFAULT_LEARNER_ID,
    ) -> float:
        state = self._get_or_init_state(learner_id, concept_id)
        return state.estimated_mastery

    def get_concept_state(
        self,
        concept_id: Union[str, Any],
        learner_id: str = DEFAULT_LEARNER_ID,
    ) -> LearnerConceptState:
        return self._get_or_init_state(learner_id, concept_id)

    def get_all_mastery(
        self,
        learner_id: str = DEFAULT_LEARNER_ID,
    ) -> Dict[str, float]:
        learner_states = self._ensure_learner(learner_id)
        return {
            cid: round(state.estimated_mastery, 4)
            for cid, state in learner_states.items()
        }

    def get_all_states(
        self,
        learner_id: str = DEFAULT_LEARNER_ID,
    ) -> Dict[str, Dict[str, Any]]:
        learner_states = self._ensure_learner(learner_id)
        return {cid: state.to_dict() for cid, state in learner_states.items()}

    def update_concept(
        self,
        concept_id: Union[str, Any],
        is_correct: bool,
        learner_id: str = DEFAULT_LEARNER_ID,
        was_assisted: bool = False,
        evidence_id: Optional[str] = None,
    ) -> BKTResult:
        """
        Update latent mastery for a single learner-concept state using standard BKT.

        Assisted attempts are tracked in counters and metadata; callers can choose
        whether to supply assisted attempts to BKT or separate them in feature
        aggregation. BKT equations strictly use `is_correct`.
        """
        if not isinstance(is_correct, bool):
            raise TypeError("is_correct must be a boolean")
        if not isinstance(was_assisted, bool):
            raise TypeError("was_assisted must be a boolean")

        cid = _normalize_concept_id(concept_id)
        params = self._resolve_params(cid)
        state = self._get_or_init_state(learner_id, cid)

        prior = max(0.0, min(1.0, float(state.estimated_mastery)))

        if is_correct:
            numerator = prior * (1.0 - params.p_slip)
            denominator = numerator + (1.0 - prior) * params.p_guess
        else:
            numerator = prior * params.p_slip
            denominator = numerator + (1.0 - prior) * (1.0 - params.p_guess)

        if denominator <= self.EPSILON:
            posterior = prior
        else:
            posterior = numerator / denominator

        posterior = max(0.0, min(1.0, posterior))
        updated_probability = posterior + (1.0 - posterior) * params.p_learn
        updated_probability = max(0.0, min(1.0, updated_probability))

        state.estimated_mastery = updated_probability
        state.last_posterior = posterior
        state.evidence_count += 1
        if is_correct:
            state.correct_count += 1
        else:
            state.incorrect_count += 1
        if was_assisted:
            state.assisted_evidence_count += 1
        else:
            state.independent_evidence_count += 1

        state.is_mastered = updated_probability >= params.mastery_threshold
        state.history.append(
            {
                "evidence_id": evidence_id,
                "is_correct": is_correct,
                "was_assisted": was_assisted,
                "prior": round(prior, 4),
                "posterior": round(posterior, 4),
                "updated": round(updated_probability, 4),
            }
        )

        raw_accuracy = state.correct_count / state.evidence_count

        return BKTResult(
            concept_id=cid,
            learner_id=state.learner_id,
            is_correct=is_correct,
            prior_probability=round(prior, 4),
            posterior_probability=round(posterior, 4),
            updated_probability=round(updated_probability, 4),
            estimated_mastery=round(updated_probability, 4),
            mastery_percentage=round(updated_probability * 100.0, 2),
            is_mastered=state.is_mastered,
            mastery_status=state.mastery_status,
            evidence_count=state.evidence_count,
            correct_count=state.correct_count,
            incorrect_count=state.incorrect_count,
            raw_accuracy=round(raw_accuracy, 4),
            was_assisted=was_assisted,
            is_calibrated=params.is_calibrated,
        )

    def update_skill(
        self,
        skill: Union[str, Any],
        is_correct: bool,
        learner_id: str = DEFAULT_LEARNER_ID,
    ) -> BKTResult:
        """Backward-compatible method name delegating to `update_concept`."""
        return self.update_concept(
            concept_id=skill,
            is_correct=is_correct,
            learner_id=learner_id,
        )

    def update_batch(
        self,
        concept_id: Union[str, Any],
        outcomes: Iterable[bool],
        learner_id: str = DEFAULT_LEARNER_ID,
    ) -> List[BKTResult]:
        """Sequentially apply a batch of boolean outcomes for one concept."""
        results: List[BKTResult] = []
        for outcome in outcomes:
            results.append(
                self.update_concept(
                    concept_id=concept_id,
                    is_correct=outcome,
                    learner_id=learner_id,
                )
            )
        return results

    def update_multi_concept(
        self,
        evidence: Dict[str, bool],
        learner_id: str = DEFAULT_LEARNER_ID,
    ) -> Dict[str, BKTResult]:
        """Update multiple independent concepts from a mapping of concept_id -> is_correct."""
        return {
            cid: self.update_concept(
                concept_id=cid,
                is_correct=is_correct,
                learner_id=learner_id,
            )
            for cid, is_correct in evidence.items()
        }

    def reset_concept(
        self,
        concept_id: Union[str, Any],
        learner_id: str = DEFAULT_LEARNER_ID,
    ) -> None:
        cid = _normalize_concept_id(concept_id)
        params = self._resolve_params(cid)
        learner_states = self._ensure_learner(learner_id)
        learner_states[cid] = self._initial_state(learner_states and learner_id.strip(), cid, params)

    def reset_skill(
        self,
        skill: Union[str, Any],
        learner_id: str = DEFAULT_LEARNER_ID,
    ) -> None:
        """Backward-compatible alias for `reset_concept`."""
        self.reset_concept(concept_id=skill, learner_id=learner_id)

    def reset_all(self, learner_id: Optional[str] = None) -> None:
        if learner_id is not None:
            key = learner_id.strip()
            self._states[key] = {
                cid: self._initial_state(key, cid, params)
                for cid, params in self.concept_parameters.items()
            }
            return

        for lid in list(self._states.keys()):
            self._states[lid] = {
                cid: self._initial_state(lid, cid, params)
                for cid, params in self.concept_parameters.items()
            }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "allow_unknown_concepts": self.allow_unknown_concepts,
            "default_parameters": self.default_parameters.to_dict(),
            "concept_parameters": {
                cid: params.to_dict()
                for cid, params in self.concept_parameters.items()
            },
            "states": {
                lid: {
                    cid: state.to_dict()
                    for cid, state in concepts.items()
                }
                for lid, concepts in self._states.items()
            },
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "BayesianKnowledgeTracer":
        concept_params = {
            cid: SkillParameters.from_dict(p)
            for cid, p in payload.get("concept_parameters", {}).items()
        }
        default_params = SkillParameters.from_dict(payload.get("default_parameters", {}))
        tracer = cls(
            concept_parameters=concept_params,
            allow_unknown_concepts=bool(payload.get("allow_unknown_concepts", False)),
            default_parameters=default_params,
        )
        states_payload = payload.get("states", {})
        tracer._states = {
            lid: {
                cid: LearnerConceptState.from_dict(s)
                for cid, s in concepts.items()
            }
            for lid, concepts in states_payload.items()
        }
        if DEFAULT_LEARNER_ID not in tracer._states:
            tracer._ensure_learner(DEFAULT_LEARNER_ID)
        return tracer


# Shared default engine configured for Web and Mobile Application Development
bkt_engine = BayesianKnowledgeTracer()

__all__ = [
    "BKTResult",
    "BayesianKnowledgeTracer",
    "DEFAULT_CONCEPT_PARAMETERS",
    "DEFAULT_LEARNER_ID",
    "LearnerConceptState",
    "MVP_CONCEPT_IDS",
    "SkillParameters",
    "bkt_engine",
    "build_default_concept_parameters",
]
