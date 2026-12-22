"""
Learner State Management Module (Web and Mobile Application Development).

Maintains multi-dimensional concept mastery vectors, misconception lifecycle,
and independent success records, reusing `ml_models` for BKT, error classification,
and structured diagnostic inference.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from app.intelligence.bkt import (
    BKTUpdateResult,
    BayesianKnowledgeTracer,
    SkillType,
    bkt_engine,
)
from app.intelligence.error_classifier import error_classifier
from app.intelligence.intervention import InterventionDecision, intervention_selector
from app.intelligence.misconceptions import (
    MisconceptionRecord,
    misconception_diagnoser,
)
from ml_models.adapters import evidence_event_from_backend_attempt
from ml_models.diagnostic_inference import diagnostic_inference_engine


class SkillStateSnapshot(BaseModel):
    """Snapshot of a single fine-grained concept state."""

    skill_name: str
    p_known: float
    mastery_percentage: float
    is_mastered: bool
    total_attempts: int
    independent_successes: int
    assisted_successes: int


class LearnerCognitiveState(BaseModel):
    """Complete multi-dimensional cognitive state of a student."""

    student_id: int
    skills: Dict[str, SkillStateSnapshot]
    active_misconceptions: Dict[str, MisconceptionRecord]
    current_activity_id: Optional[int] = None
    activity_attempt_count: int = 0
    current_scaffolding_level: int = 0
    last_intervention_successful: Optional[bool] = None
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class LearnerStateManager:
    """
    Manages the lifecycle of a learner's cognitive state across Web and Mobile
    Application Development concepts.
    """

    def __init__(self, tracer: Optional[BayesianKnowledgeTracer] = None):
        self.tracer = tracer or bkt_engine

    def initialize_state(self, student_id: int) -> LearnerCognitiveState:
        """Initializes a new learner cognitive state with Web & Mobile concept priors."""
        skills: Dict[str, SkillStateSnapshot] = {}
        for skill in SkillType:
            params = self.tracer.get_skill_params(skill)
            skills[skill.value] = SkillStateSnapshot(
                skill_name=skill.value,
                p_known=params.p_init,
                mastery_percentage=round(params.p_init * 100.0, 1),
                is_mastered=params.p_init >= params.mastery_threshold,
                total_attempts=0,
                independent_successes=0,
                assisted_successes=0,
            )

        return LearnerCognitiveState(
            student_id=student_id,
            skills=skills,
            active_misconceptions={},
            activity_attempt_count=0,
            current_scaffolding_level=0,
        )

    def process_submission_evidence(
        self,
        state: LearnerCognitiveState,
        activity_id: int,
        code: str,
        is_passed: bool,
        was_assisted: bool,
        compile_output: Optional[str] = None,
        stderr: Optional[str] = None,
        test_failures: Optional[List[Dict[str, Any]]] = None,
        target_concept_id: str = SkillType.HTML_FORMS.value,
        technology: str = "auto",
    ) -> Dict[str, Any]:
        """
        Processes submission evidence to update concept BKT states, candidate/confirmed
        misconceptions, ML diagnostic inference, and recommended scaffolding.
        """
        if state.current_activity_id != activity_id:
            state.current_activity_id = activity_id
            state.activity_attempt_count = 0
            state.current_scaffolding_level = 0
            state.last_intervention_successful = None

        state.activity_attempt_count += 1
        has_syntax_or_validation_error = bool(compile_output and compile_output.strip())

        # 1. Error Classification (delegates to ml_models.error_diagnosis)
        classified_errors = error_classifier.classify_execution(
            code=code,
            compile_output=compile_output,
            stderr=stderr,
            test_failures=test_failures,
            technology=technology,
        )

        # 2. Misconception Evidence Accumulation
        # INVARIANT: Single errors remain candidates; repeated errors confirm
        if not is_passed:
            state.active_misconceptions = misconception_diagnoser.evaluate_errors(
                classified_errors=classified_errors,
                existing_history=state.active_misconceptions,
            )
        else:
            state.active_misconceptions = misconception_diagnoser.mark_resolved_misconceptions(
                state.active_misconceptions,
                successful_run=is_passed and not was_assisted,
            )

        # 3. Objective Evidence Mapping to Discrete Web & Mobile Concepts
        failed_concepts = {e.concept_id for e in classified_errors}
        evidence_map: Dict[SkillType, bool] = {}
        for skill_enum in SkillType:
            if skill_enum.value in failed_concepts:
                evidence_map[skill_enum] = False
            elif skill_enum.value == target_concept_id:
                evidence_map[skill_enum] = is_passed

        if not evidence_map:
            evidence_map[SkillType.HTML_FORMS] = is_passed

        # 4. Bayesian Knowledge Tracing Updates (delegates to ml_models.bkt)
        bkt_results: Dict[str, BKTUpdateResult] = {}
        for skill_enum, skill_passed in evidence_map.items():
            current_snap = state.skills[skill_enum.value]
            bkt_res = self.tracer.update_skill(
                skill=skill_enum,
                current_p_known=current_snap.p_known,
                is_correct=skill_passed,
            )
            bkt_results[skill_enum.value] = bkt_res

            current_snap.p_known = bkt_res.next_prior_p_known
            current_snap.mastery_percentage = bkt_res.mastery_percentage
            current_snap.is_mastered = bkt_res.is_mastered
            current_snap.total_attempts += 1
            if skill_passed:
                if was_assisted:
                    current_snap.assisted_successes += 1
                else:
                    current_snap.independent_successes += 1

        # 5. Structured ML Diagnostic Inference Snapshot
        concept_for_event = (
            target_concept_id
            if target_concept_id in state.skills
            else SkillType.HTML_FORMS.value
        )
        ev = evidence_event_from_backend_attempt(
            attempt={
                "id": f"act_{activity_id}_att_{state.activity_attempt_count}",
                "student_id": state.student_id,
                "activity_id": activity_id,
                "attempt_number": state.activity_attempt_count,
                "is_correct": is_passed,
                "score": 100.0 if is_passed else 0.0,
                "was_assisted": was_assisted,
                "scaffolding_level_accessed": state.current_scaffolding_level,
            },
            concept_id=concept_for_event,
            error_codes=[e.rule_code for e in classified_errors if e.rule_code != "UNKNOWN"],
            error_categories=[e.category.value for e in classified_errors],
        )
        ml_diag = diagnostic_inference_engine.diagnose_from_events(
            student_id=state.student_id,
            events=[ev],
        )

        # 6. Independent Success Ratio
        total_successes = sum(
            s.independent_successes + s.assisted_successes for s in state.skills.values()
        )
        independent_successes = sum(
            s.independent_successes for s in state.skills.values()
        )
        independent_ratio = (
            (independent_successes / total_successes) if total_successes > 0 else 0.5
        )

        # 7. Adaptive Intervention Selection
        skill_masteries = {s_name: s_snap.p_known for s_name, s_snap in state.skills.items()}
        intervention_decision: Optional[InterventionDecision] = None

        if not is_passed:
            intervention_decision = intervention_selector.select_intervention(
                skill_mastery=skill_masteries,
                misconception_history=state.active_misconceptions,
                activity_attempt_count=state.activity_attempt_count,
                current_scaffolding_level=state.current_scaffolding_level,
                independent_success_ratio=independent_ratio,
                last_intervention_successful=state.last_intervention_successful,
                has_compilation_error=has_syntax_or_validation_error,
                target_concept_id=concept_for_event,
            )
            state.current_scaffolding_level = intervention_decision.selected_level.value

        state.last_updated = datetime.now(timezone.utc)

        return {
            "is_passed": is_passed,
            "was_assisted": was_assisted,
            "classified_errors": [e.model_dump() for e in classified_errors],
            "active_misconceptions": {
                k: v.model_dump() for k, v in state.active_misconceptions.items()
            },
            "bkt_updates": {k: v.model_dump() for k, v in bkt_results.items()},
            "ml_diagnostics": {
                k: v.model_dump(mode="json") for k, v in ml_diag.items()
            },
            "recommended_intervention": (
                intervention_decision.model_dump() if intervention_decision else None
            ),
            "state_snapshot": state.model_dump(),
        }


learner_state_manager = LearnerStateManager()
