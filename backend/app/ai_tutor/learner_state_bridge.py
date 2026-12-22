"""
Learner-State Integration Bridge.
Connects database skill tracking, Bayesian Knowledge Tracing (BKT),
and misconception diagnosis to the AI Tutoring context.
"""

from typing import Dict, Any, List, Optional, Tuple
from collections import defaultdict
from sqlalchemy.orm import Session
from app.content.web_misconceptions import get_default_web_rules
from app.models.activity import Activity
from app.models.code_submission import CodeSubmission
from app.models.learner_skill_state import LearnerSkillState
from app.models.intervention import Intervention
from app.models.attempt import Attempt
from app.intelligence.bkt import SkillType, BayesianKnowledgeTracer
from app.intelligence.misconception_engine import MisconceptionEngine
from app.intelligence.misconceptions import CognitiveMisconceptionDiagnoser, get_default_diagnoser
from app.core.logging import logger


class LearnerStateBridge:
    """
    Translates raw database metrics and cognitive tracing algorithms
    into high-fidelity pedagogical indicators for AI tutoring.
    """

    def __init__(self, diagnoser: Optional[CognitiveMisconceptionDiagnoser] = None):
        self.diagnoser = diagnoser or get_default_diagnoser()
        self.rule_engine = MisconceptionEngine(rules=get_default_web_rules())
        self.bkt_tracer = BayesianKnowledgeTracer()

    def _get_student_misconceptions_from_db(
        self,
        db: Session,
        student_id: int,
    ) -> Tuple[List[str], List[str]]:
        """Derives per-student candidate and confirmed misconceptions strictly from DB evidence."""
        attempts = (
            db.query(Attempt)
            .filter(Attempt.student_id == student_id, Attempt.activity_id.isnot(None))
            .order_by(Attempt.completed_at.asc(), Attempt.id.asc())
            .all()
        )
        if not attempts:
            return [], []

        activity_ids = {a.activity_id for a in attempts if a.activity_id is not None}
        activities = {
            a.id: a for a in db.query(Activity).filter(Activity.id.in_(activity_ids)).all()
        } if activity_ids else {}

        latest_pass_by_topic: Dict[int, bool] = {}
        for att in attempts:
            act = activities.get(att.activity_id)
            if act:
                latest_pass_by_topic[act.topic_id] = bool(att.is_correct)

        failed_ids = [a.id for a in attempts if not a.is_correct]
        if not failed_ids:
            return [], []

        submissions = db.query(CodeSubmission).filter(CodeSubmission.attempt_id.in_(failed_ids)).all()
        hits: Dict[str, Dict[str, Any]] = {}
        for sub in submissions:
            exec_res = sub.execution_results[0] if sub.execution_results else None
            diagnosed = self.rule_engine.diagnose(
                code=sub.source_code,
                compiler_error=(exec_res.compiler_output if exec_res else "") or "",
                runtime_error=(exec_res.stderr if exec_res else "") or "",
            )
            act = activities.get(sub.activity_id)
            for d in diagnosed:
                entry = hits.setdefault(
                    d["rule_code"],
                    {"name": d["name"], "attempts": set(), "activities": set(), "topic_ids": defaultdict(int)},
                )
                entry["attempts"].add(sub.attempt_id)
                entry["activities"].add(sub.activity_id)
                if act:
                    entry["topic_ids"][act.topic_id] += 1

        confirmed: List[str] = []
        candidates: List[str] = []
        for entry in hits.values():
            primary_topic = max(entry["topic_ids"], key=entry["topic_ids"].get) if entry["topic_ids"] else None
            # Skip patterns whose latest attempt on the primary topic succeeded.
            if primary_topic is not None and latest_pass_by_topic.get(primary_topic) is True:
                continue
            if len(entry["attempts"]) >= 2 and len(entry["activities"]) >= 2:
                confirmed.append(entry["name"])
            else:
                candidates.append(entry["name"])
        return confirmed, candidates

    def get_learner_cognitive_profile(
        self,
        db: Optional[Session],
        student_id: int,
        topic_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Gathers multi-skill mastery probabilities, cognitive proficiency label,
        and recent pedagogical intervention logs.
        """
        mastery_map: Dict[str, float] = {}
        recent_interventions: List[str] = []
        recent_errors: List[str] = []
        confirmed_misconceptions: List[str] = []
        candidate_misconceptions: List[str] = []

        if db is not None:
            try:
                # Query topic skill state if available
                query = db.query(LearnerSkillState).filter(LearnerSkillState.student_id == student_id)
                if topic_id:
                    query = query.filter(LearnerSkillState.topic_id == topic_id)
                states = query.all()

                for state in states:
                    topic_name = state.topic.name if state.topic else f"topic_{state.topic_id}"
                    mastery_map[topic_name] = round(state.p_known, 3)

                # Query recent interventions
                interventions = (
                    db.query(Intervention)
                    .filter(Intervention.student_id == student_id)
                    .order_by(Intervention.created_at.desc())
                    .limit(3)
                    .all()
                )
                for inv in interventions:
                    recent_interventions.append(
                        f"Tier {inv.scaffolding_tier} ({inv.intervention_type}): {inv.trigger_reason}"
                    )

                # Query recent attempts for error logs
                attempts = (
                    db.query(Attempt)
                    .filter(Attempt.student_id == student_id)
                    .order_by(Attempt.started_at.desc())
                    .limit(3)
                    .all()
                )
                for att in attempts:
                    if not att.is_correct:
                        recent_errors.append(f"Failed attempt #{att.attempt_number} (score: {att.score})")

                # Derive per-student misconceptions from persisted DB evidence
                confirmed_misconceptions, candidate_misconceptions = self._get_student_misconceptions_from_db(
                    db=db,
                    student_id=student_id,
                )

            except Exception as exc:
                logger.warning(f"LearnerStateBridge DB query failed: {exc}")

        # Fallback / baseline defaults if no DB records exist yet (Web & Mobile MVP concepts)
        if not mastery_map:
            mastery_map = {
                SkillType.HTML_FORMS.value: 0.25,
                SkillType.CSS_FLEXBOX.value: 0.20,
                SkillType.JS_VARIABLES_FUNCTIONS.value: 0.20,
                SkillType.DOM_MANIPULATION.value: 0.18,
                SkillType.EVENT_HANDLING.value: 0.18,
                SkillType.FORM_VALIDATION.value: 0.18,
            }

        avg_mastery = sum(mastery_map.values()) / max(len(mastery_map), 1)
        proficiency_label = self._calculate_proficiency_label(avg_mastery)

        return {
            "estimated_mastery": mastery_map,
            "average_mastery": round(avg_mastery, 3),
            "mastery_level_label": proficiency_label,
            "recent_interventions": recent_interventions,
            "recent_errors": recent_errors,
            "confirmed_misconceptions": confirmed_misconceptions,
            "candidate_misconceptions": candidate_misconceptions,
        }

    @staticmethod
    def _calculate_proficiency_label(mastery: float) -> str:
        """Categorizes raw probability into a pedagogical descriptor."""
        if mastery >= 0.85:
            return "Mastered"
        if mastery >= 0.65:
            return "Competent"
        if mastery >= 0.40:
            return "Developing"
        return "Novice"


# Singleton instance
learner_state_bridge = LearnerStateBridge()
