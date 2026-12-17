"""
Explainable Diagnostic Inference and Reassessment Analysis.

Combines:
- BKT latent concept mastery estimates
- Feature-engineered evidence volume, independence, task diversity, and trends
- Error recurrence across tasks
- Prerequisite concept context
- Before-vs-after reassessment comparisons

Critical Guarantees:
- Assisted success is never treated as equivalent to independent mastery.
- Insufficient evidence is explicitly distinguished from knowledge gaps.
- Possible misconceptions require repeated relevant evidence (never a single error).
- One correct reassessment never automatically marks a concept as mastered.
- Certainty (`confidence`) is calibrated conservatively and never overstated.
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Union

from ml_models.bkt import BayesianKnowledgeTracer, SkillParameters
from ml_models.course_topics import COURSE_TAXONOMY
from ml_models.feature_engineering import (
    extract_concept_features,
    validate_evidence_stream,
)
from ml_models.schemas import (
    AssessmentEvidenceEvent,
    ConceptDiagnosticOutput,
    ConceptFeatures,
    DiagnosisState,
    ReassessmentComparison,
    ReassessmentStatus,
)


MODEL_VERSION = "2.0.0-web-diagnostic-rules"


@dataclass(frozen=True)
class DiagnosticThresholds:
    """Configurable thresholds governing explainable diagnostic classification."""

    min_evidence_for_diagnosis: int = 2
    min_independent_for_strong: int = 2
    strong_mastery_threshold: float = 0.85
    strong_independent_rate: float = 0.75
    developing_mastery_threshold: float = 0.50
    misconception_min_occurrences: int = 2
    misconception_min_distinct_tasks: int = 2
    reassessment_min_followup: int = 2
    max_confidence: float = 0.95


class DiagnosticInferenceEngine:
    """
    Combines BKT mastery estimation with feature-engineered evidence to infer
    explainable concept-level diagnostic states.
    """

    def __init__(
        self,
        thresholds: Optional[DiagnosticThresholds] = None,
        model_version: str = MODEL_VERSION,
    ):
        self.thresholds = thresholds or DiagnosticThresholds()
        self.model_version = model_version

    def diagnose_concept(
        self,
        student_id: Union[int, str],
        concept_id: str,
        features: ConceptFeatures,
        mastery_estimate: float,
        *,
        course_id: str = "web_mobile_app_dev",
        assessment_id: Optional[Union[int, str]] = None,
        prerequisite_states: Optional[Dict[str, DiagnosisState]] = None,
        prerequisite_masteries: Optional[Dict[str, float]] = None,
        reassessment_status: ReassessmentStatus = ReassessmentStatus.NOT_REASSESSED,
        bkt_details: Optional[Dict[str, Any]] = None,
    ) -> ConceptDiagnosticOutput:
        """Infer a structured, explainable diagnostic state for one concept."""
        t = self.thresholds
        mastery = max(0.0, min(1.0, float(mastery_estimate)))

        # Compute raw scores strictly separately from BKT mastery_estimate
        raw_independent = features.independent_correct_rate
        raw_overall: Optional[float] = None
        if features.valid_evidenced_attempts > 0:
            total_correct = features.independent_correct_count + features.assisted_correct_count
            raw_overall = round(total_correct / features.valid_evidenced_attempts, 4)

        mastery_status: str
        if features.valid_evidenced_attempts == 0:
            mastery_status = "not_started"
        elif (
            mastery >= t.strong_mastery_threshold
            and features.independent_attempts >= t.min_independent_for_strong
            and (raw_independent or 0.0) >= t.strong_independent_rate
        ):
            mastery_status = "mastered"
        else:
            mastery_status = "in_progress"

        # Check prerequisite gaps when taxonomy defines prerequisites
        prereq_gaps: List[str] = []
        concept_meta = COURSE_TAXONOMY.get(concept_id)
        if concept_meta:
            for prereq_id in concept_meta.prerequisites:
                if prerequisite_states and prerequisite_states.get(prereq_id) in (
                    DiagnosisState.KNOWLEDGE_GAP,
                    DiagnosisState.RECURRING_ERROR,
                    DiagnosisState.POSSIBLE_MISCONCEPTION,
                ):
                    prereq_gaps.append(prereq_id)
                elif prerequisite_masteries and prerequisite_masteries.get(prereq_id, 1.0) < t.developing_mastery_threshold:
                    prereq_gaps.append(prereq_id)

        dominant_category = self._dominant_error_category(features)
        misconception_codes = self._qualifying_misconception_codes(features)

        # Decision hierarchy (explainable and deterministic)
        if features.valid_evidenced_attempts < t.min_evidence_for_diagnosis:
            state = DiagnosisState.INSUFFICIENT_EVIDENCE
            priority = "low"
            reason = (
                f"Only {features.valid_evidenced_attempts} valid evidenced attempt(s) observed for "
                f"'{concept_id}' (minimum required: {t.min_evidence_for_diagnosis}). "
                "Collect additional independent evidence before concluding mastery or a knowledge gap."
            )
            if features.missing_evidence_count > 0:
                reason += f" ({features.missing_evidence_count} ungraded/missing event(s) were not treated as errors.)"

        elif misconception_codes and (raw_independent is None or raw_independent < t.strong_independent_rate or mastery < t.strong_mastery_threshold):
            state = DiagnosisState.POSSIBLE_MISCONCEPTION
            priority = "critical"
            reason = (
                f"Repeated error pattern(s) {misconception_codes} observed across "
                f"multiple tasks (distinct tasks={features.distinct_tasks_count}) with "
                f"BKT mastery={mastery:.2f}. Indicates a possible conceptual misconception requiring targeted review."
            )

        elif features.recurring_error_codes and (raw_independent is None or raw_independent < t.strong_independent_rate):
            state = DiagnosisState.RECURRING_ERROR
            priority = "high"
            reason = (
                f"Recurring error code(s) {features.recurring_error_codes} detected across "
                f"{features.valid_evidenced_attempts} attempt(s) (BKT mastery={mastery:.2f}). "
                "Needs targeted error correction and follow-up verification."
            )

        elif mastery < t.developing_mastery_threshold or (
            raw_independent is not None and raw_independent < t.developing_mastery_threshold and features.independent_attempts >= t.min_evidence_for_diagnosis
        ):
            state = DiagnosisState.KNOWLEDGE_GAP
            priority = "high"
            reason = (
                f"Low estimated mastery (BKT={mastery:.2f}) and/or weak independent accuracy "
                f"({raw_independent if raw_independent is not None else 'N/A'}) across "
                f"{features.valid_evidenced_attempts} attempt(s) indicate a foundational knowledge gap."
            )
            if prereq_gaps:
                reason += f" Prerequisite gap(s) detected in: {prereq_gaps}."

        elif (
            mastery >= t.strong_mastery_threshold
            and features.independent_attempts >= t.min_independent_for_strong
            and (raw_independent is not None and raw_independent >= t.strong_independent_rate)
            and not features.recurring_error_codes
        ):
            state = DiagnosisState.STRONG
            priority = "none"
            reason = (
                f"Strong estimated mastery (BKT={mastery:.2f}) corroborated by "
                f"{features.independent_correct_count}/{features.independent_attempts} "
                f"independent correct attempt(s) across {features.distinct_tasks_count} task(s)."
            )

        else:
            state = DiagnosisState.DEVELOPING
            priority = "medium"
            if features.assisted_attempts > 0 and features.independent_attempts < t.min_independent_for_strong:
                reason = (
                    f"Assisted progress observed ({features.assisted_correct_count}/{features.assisted_attempts} "
                    f"assisted correct), but only {features.independent_attempts} independent attempt(s) recorded. "
                    "Assisted success does not establish independent mastery."
                )
            else:
                reason = (
                    f"Developing competence (BKT={mastery:.2f}, trend={features.recent_trend}). "
                    "Continue independent practice across varied tasks."
                )

        if prereq_gaps and state == DiagnosisState.DEVELOPING:
            reason += f" Note prerequisite gap(s): {prereq_gaps}."

        confidence = self._compute_confidence(features, state)

        return ConceptDiagnosticOutput(
            student_id=student_id,
            course_id=course_id,
            assessment_id=assessment_id,
            concept_id=concept_id,
            mastery_estimate=round(mastery, 4),
            raw_independent_score=raw_independent,
            raw_overall_score=raw_overall,
            mastery_status=mastery_status,  # type: ignore[arg-type]
            diagnosis_state=state,
            error_category=dominant_category,
            confidence=confidence,
            evidence_count=features.valid_evidenced_attempts,
            supporting_evidence_ids=list(features.supporting_evidence_ids),
            reason=reason,
            recommended_priority=priority,  # type: ignore[arg-type]
            reassessment_status=reassessment_status,
            model_version=self.model_version,
            prerequisite_gaps=prereq_gaps,
            bkt_details=bkt_details,
        )

    def diagnose_from_events(
        self,
        student_id: Union[int, str],
        events: Sequence[Union[AssessmentEvidenceEvent, Dict[str, Any]]],
        *,
        tracer: Optional[BayesianKnowledgeTracer] = None,
        course_id: str = "web_mobile_app_dev",
        assessment_id: Optional[Union[int, str]] = None,
        allow_unknown_concepts: bool = False,
    ) -> Dict[str, ConceptDiagnosticOutput]:
        """
        End-to-end pipeline: validate events, extract features, run sequential BKT
        per concept (using independent or all graded attempts cleanly), and produce
        structured per-concept diagnostic outputs.
        """
        validated = validate_evidence_stream(
            events, allow_unknown_concepts=allow_unknown_concepts
        )
        features_by_concept = extract_concept_features(
            validated, allow_unknown_concepts=allow_unknown_concepts
        )

        engine = tracer or BayesianKnowledgeTracer(
            allow_unknown_concepts=allow_unknown_concepts
        )
        learner_key = str(student_id)

        # Feed valid graded outcomes to BKT sequentially per concept.
        # Assisted successes should not inflate BKT mastery as full independent mastery:
        # we only update BKT directly on independent attempts or assisted failures,
        # while still recording assisted attempts in ConceptFeatures.
        bkt_snapshots: Dict[str, Dict[str, Any]] = {}
        for ev in validated:
            if ev.is_correct is None:
                continue
            if ev.was_assisted and ev.is_correct:
                # Track in learner state without over-crediting assisted success as independent mastery
                state = engine.get_concept_state(ev.concept_id, learner_id=learner_key)
                state.assisted_evidence_count += 1
                continue

            res = engine.update_concept(
                concept_id=ev.concept_id,
                is_correct=ev.is_correct,
                learner_id=learner_key,
                was_assisted=ev.was_assisted,
                evidence_id=ev.evidence_id,
            )
            bkt_snapshots[ev.concept_id] = res.to_dict()

        masteries = {
            cid: engine.get_mastery(cid, learner_id=learner_key)
            for cid in features_by_concept
        }

        # Order concepts so prerequisites are evaluated first when available
        ordered_cids = self._topological_concept_order(list(features_by_concept.keys()))
        outputs: Dict[str, ConceptDiagnosticOutput] = {}
        states_map: Dict[str, DiagnosisState] = {}

        for cid in ordered_cids:
            diag = self.diagnose_concept(
                student_id=student_id,
                concept_id=cid,
                features=features_by_concept[cid],
                mastery_estimate=masteries[cid],
                course_id=course_id,
                assessment_id=assessment_id,
                prerequisite_states=states_map,
                prerequisite_masteries=masteries,
                bkt_details=bkt_snapshots.get(cid),
            )
            outputs[cid] = diag
            states_map[cid] = diag.diagnosis_state

        return outputs

    def compare_reassessment(
        self,
        before_output: ConceptDiagnosticOutput,
        before_features: ConceptFeatures,
        after_output: ConceptDiagnosticOutput,
        after_features: ConceptFeatures,
        followup_events: Optional[Sequence[AssessmentEvidenceEvent]] = None,
    ) -> ReassessmentComparison:
        """
        Compare learner diagnostic state and evidence before and after reassessment.

        Enforces:
        - A single correct reassessment does NOT mark a concept as mastered.
        - Explicitly distinguishes insufficient follow-up evidence, resolved
          recurring errors, persistent gaps, and misconception resolution/confirmation.
        """
        if before_output.concept_id != after_output.concept_id:
            raise ValueError("Cannot compare reassessment across different concepts")

        concept_id = after_output.concept_id
        t = self.thresholds

        if followup_events is not None:
            followup_valid = [e for e in followup_events if e.is_correct is not None]
            followup_indep_correct = sum(
                1 for e in followup_valid if e.is_correct and not e.was_assisted
            )
            followup_count = len(followup_valid)
        else:
            followup_count = max(
                0,
                after_features.reassessment_attempts
                or (after_features.valid_evidenced_attempts - before_features.valid_evidenced_attempts),
            )
            followup_indep_correct = after_features.reassessment_independent_correct or max(
                0,
                after_features.independent_correct_count - before_features.independent_correct_count,
            )

        before_recurring = set(before_features.recurring_error_codes)
        after_recurring = set(after_features.recurring_error_codes)

        # Errors considered resolved only if follow-up evidence exists and they did not recur in follow-up
        if followup_events is not None:
            followup_errors: Dict[str, int] = {}
            for ev in followup_events:
                for code in ev.error_codes:
                    followup_errors[code] = followup_errors.get(code, 0) + 1
            resolved_errors = sorted(
                code for code in before_recurring if followup_errors.get(code, 0) == 0
            )
            remaining_errors = sorted(
                code for code in before_recurring if followup_errors.get(code, 0) > 0
            )
        else:
            resolved_errors = sorted(before_recurring - after_recurring)
            remaining_errors = sorted(before_recurring & after_recurring)

        mastery_delta = round(after_output.mastery_estimate - before_output.mastery_estimate, 4)
        before_ind = before_features.independent_correct_rate
        after_ind = after_features.independent_correct_rate

        improved_independent = (
            after_ind is not None
            and (before_ind is None or after_ind > before_ind)
            and followup_indep_correct > 0
        )
        improved_performance = (
            mastery_delta > 0.03 or improved_independent
        )

        insufficient_followup = followup_count < t.reassessment_min_followup and followup_indep_correct < t.reassessment_min_followup

        # Never mark mastered after only 1 reassessment attempt
        mastered_after = (
            after_output.diagnosis_state == DiagnosisState.STRONG
            and followup_indep_correct >= t.reassessment_min_followup
            and not remaining_errors
        )

        # Misconception status resolution vs confirmation
        had_misconception = before_output.diagnosis_state == DiagnosisState.POSSIBLE_MISCONCEPTION
        still_misconception = after_output.diagnosis_state == DiagnosisState.POSSIBLE_MISCONCEPTION
        if had_misconception:
            if not insufficient_followup and not remaining_errors and followup_indep_correct >= t.reassessment_min_followup:
                misconception_status = "resolved"
            elif remaining_errors or still_misconception:
                misconception_status = "confirmed"
            else:
                misconception_status = "candidate"
        elif still_misconception:
            misconception_status = "confirmed"
        else:
            misconception_status = "none"

        persistent_gap = (
            after_output.diagnosis_state in (
                DiagnosisState.KNOWLEDGE_GAP,
                DiagnosisState.RECURRING_ERROR,
                DiagnosisState.POSSIBLE_MISCONCEPTION,
            )
            and not improved_performance
        )

        if insufficient_followup:
            status = ReassessmentStatus.INSUFFICIENT_FOLLOWUP
            reason = (
                f"Follow-up evidence is insufficient ({followup_count} graded reassessment attempt(s), "
                f"{followup_indep_correct} independent correct). A single reassessment pass cannot confirm mastery."
            )
        elif misconception_status == "resolved":
            status = ReassessmentStatus.MISCONCEPTION_RESOLVED
            reason = (
                f"Previously flagged misconception error(s) {resolved_errors} did not recur across "
                f"{followup_indep_correct} independent reassessment pass(es)."
            )
        elif misconception_status == "confirmed":
            status = ReassessmentStatus.MISCONCEPTION_CONFIRMED
            reason = (
                f"Misconception pattern persisted in reassessment ({remaining_errors}). "
                "Requires focused conceptual remediation."
            )
        elif resolved_errors and not remaining_errors and improved_performance:
            status = ReassessmentStatus.RECURRING_ERROR_RESOLVED
            reason = (
                f"Recurring error(s) {resolved_errors} resolved and independent performance improved "
                f"(mastery delta={mastery_delta:+.2f})."
            )
        elif persistent_gap:
            status = ReassessmentStatus.PERSISTENT_GAP
            reason = (
                f"Knowledge gap or recurring error persists after reassessment "
                f"(state={after_output.diagnosis_state.value}, mastery={after_output.mastery_estimate:.2f})."
            )
        elif improved_performance:
            status = ReassessmentStatus.IMPROVED
            reason = (
                f"Performance improved on reassessment (mastery {before_output.mastery_estimate:.2f} -> "
                f"{after_output.mastery_estimate:.2f}, mastered={mastered_after})."
            )
        else:
            status = ReassessmentStatus.PERSISTENT_GAP
            reason = "No meaningful improvement detected on reassessment."

        combined_ids = list(
            dict.fromkeys(
                list(before_output.supporting_evidence_ids)
                + list(after_output.supporting_evidence_ids)
            )
        )

        return ReassessmentComparison(
            concept_id=concept_id,
            before_state=before_output.diagnosis_state,
            after_state=after_output.diagnosis_state,
            before_mastery=before_output.mastery_estimate,
            after_mastery=after_output.mastery_estimate,
            mastery_delta=mastery_delta,
            before_independent_rate=before_ind,
            after_independent_rate=after_ind,
            reassessment_status=status,
            improved_performance=improved_performance,
            persistent_knowledge_gap=persistent_gap,
            resolved_recurring_errors=resolved_errors,
            remaining_recurring_errors=remaining_errors,
            misconception_status=misconception_status,  # type: ignore[arg-type]
            insufficient_followup_evidence=insufficient_followup,
            mastered_after_reassessment=mastered_after,
            reason=reason,
            supporting_evidence_ids=combined_ids,
        )

    def _qualifying_misconception_codes(self, features: ConceptFeatures) -> List[str]:
        t = self.thresholds
        qualifying: List[str] = []
        for code, count in features.error_code_counts.items():
            distinct_tasks = features.error_distinct_task_counts.get(code, 1)
            if (
                count >= t.misconception_min_occurrences
                and distinct_tasks >= t.misconception_min_distinct_tasks
            ):
                qualifying.append(code)
        return sorted(qualifying)

    @staticmethod
    def _dominant_error_category(features: ConceptFeatures) -> Optional[str]:
        if not features.error_category_counts:
            return None
        return max(
            sorted(features.error_category_counts.keys()),
            key=lambda cat: features.error_category_counts[cat],
        )

    def _compute_confidence(
        self,
        features: ConceptFeatures,
        state: DiagnosisState,
    ) -> float:
        """Conservatively compute diagnostic confidence from evidence volume and task diversity."""
        if state == DiagnosisState.INSUFFICIENT_EVIDENCE:
            return round(min(0.35, 0.15 * features.valid_evidenced_attempts), 2)

        volume_factor = min(1.0, features.valid_evidenced_attempts / 5.0)
        diversity_factor = min(1.0, features.distinct_tasks_count / 3.0)
        raw_conf = 0.40 + (0.35 * volume_factor) + (0.20 * diversity_factor)
        if features.independent_attempts == 0:
            raw_conf = min(raw_conf, 0.65)
        return round(min(self.thresholds.max_confidence, raw_conf), 2)

    @staticmethod
    def _topological_concept_order(concept_ids: List[str]) -> List[str]:
        id_set = set(concept_ids)
        visited: set[str] = set()
        ordered: List[str] = []

        def visit(cid: str) -> None:
            if cid in visited:
                return
            visited.add(cid)
            meta = COURSE_TAXONOMY.get(cid)
            if meta:
                for prereq in meta.prerequisites:
                    if prereq in id_set:
                        visit(prereq)
            ordered.append(cid)

        for cid in sorted(concept_ids):
            visit(cid)
        return ordered


diagnostic_inference_engine = DiagnosticInferenceEngine()

__all__ = [
    "DiagnosticInferenceEngine",
    "DiagnosticThresholds",
    "MODEL_VERSION",
    "diagnostic_inference_engine",
]
