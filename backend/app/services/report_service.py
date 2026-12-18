"""
Knowledge-gap report builder.

Derives a cautious, evidence-linked report from persisted attempts, BKT skill
states and re-diagnosed failed submissions. Observed facts (attempts, scores)
are kept separate from inferences (diagnosis state, possible misconception).
Nothing here is a trained model; rules come from the Web & Mobile rule catalog.
"""

from collections import defaultdict
from datetime import datetime, timezone
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.content.web_misconceptions import get_default_web_rules
from app.intelligence.misconception_engine import MisconceptionEngine
from app.models.activity import Activity
from app.models.attempt import Attempt
from app.models.assessment_session import DiagnosisReview
from app.models.code_submission import CodeSubmission
from app.models.learner_skill_state import LearnerSkillState
from app.models.topic import Topic
from app.models.unit import Unit
from app.schemas.report import ConceptFinding, ErrorFinding, KnowledgeGapReport, NextPriority

DIAGNOSTIC_VERSION = "report_rules_v1"
STRONG_MASTERY = 0.85
MIN_INDEPENDENT_SUCCESSES = 2

_engine = MisconceptionEngine(rules=get_default_web_rules())


def _trend(outcomes: List[bool]) -> str:
    """Compare the earlier and later half of attempt outcomes (oldest first)."""
    if len(outcomes) < 2:
        return "NONE"
    half = len(outcomes) // 2
    early = sum(outcomes[:half]) / half
    late = sum(outcomes[half:]) / (len(outcomes) - half)
    if late > early:
        return "UP"
    if late < early:
        return "DOWN"
    return "FLAT"


def _concept_state(attempts: int, state: Optional[LearnerSkillState]) -> str:
    if attempts == 0 or state is None:
        return "INSUFFICIENT_EVIDENCE"
    if state.p_known >= STRONG_MASTERY and state.independent_success_count >= MIN_INDEPENDENT_SUCCESSES:
        return "STRONG"
    if state.consecutive_failures >= 2:
        return "NEEDS_ATTENTION"
    if attempts < 2:
        return "INSUFFICIENT_EVIDENCE"
    return "DEVELOPING"


def build_report(db: Session, learner_id: int) -> KnowledgeGapReport:
    topics = db.query(Topic).join(Unit).order_by(Unit.unit_number, Topic.order_index).all()
    states = {
        s.topic_id: s for s in db.query(LearnerSkillState).filter(LearnerSkillState.student_id == learner_id).all()
    }
    activities = {a.id: a for a in db.query(Activity).all()}

    attempts: List[Attempt] = (
        db.query(Attempt)
        .filter(Attempt.student_id == learner_id, Attempt.activity_id.isnot(None))
        .order_by(Attempt.completed_at.asc(), Attempt.id.asc())
        .all()
    )
    by_topic: Dict[int, List[Attempt]] = defaultdict(list)
    for a in attempts:
        act = activities.get(a.activity_id)
        if act:
            by_topic[act.topic_id].append(a)

    # Re-diagnose failed submissions with the deterministic rule catalog.
    failed_ids = [a.id for a in attempts if not a.is_correct]
    submissions = (
        db.query(CodeSubmission).filter(CodeSubmission.attempt_id.in_(failed_ids)).all() if failed_ids else []
    )
    hits: Dict[str, dict] = {}
    for sub in submissions:
        exec_res = sub.execution_results[0] if sub.execution_results else None
        diagnosed = _engine.diagnose(
            code=sub.source_code,
            compiler_error=(exec_res.compiler_output if exec_res else "") or "",
            runtime_error=(exec_res.stderr if exec_res else "") or "",
        )
        act = activities.get(sub.activity_id)
        for d in diagnosed:
            h = hits.setdefault(d["rule_code"], {"d": d, "attempts": [], "activities": set(), "topic_ids": defaultdict(int)})
            if sub.attempt_id not in h["attempts"]:
                h["attempts"].append(sub.attempt_id)
            h["activities"].add(sub.activity_id)
            if act:
                h["topic_ids"][act.topic_id] += 1

    reviews = {}
    for r in db.query(DiagnosisReview).filter(DiagnosisReview.student_id == learner_id).order_by(DiagnosisReview.id.asc()).all():
        reviews[r.rule_code] = r  # latest decision wins

    topic_by_id = {t.id: t for t in topics}
    concepts: List[ConceptFinding] = []
    for t in topics:
        t_attempts = by_topic.get(t.id, [])
        st = states.get(t.id)
        diag = _concept_state(len(t_attempts), st)
        first_score = t_attempts[0].score if t_attempts else None
        latest_score = t_attempts[-1].score if t_attempts else None
        if len(t_attempts) < 2:
            change = "NONE"
        elif latest_score > first_score:
            change = "IMPROVED"
        elif latest_score < first_score:
            change = "DECLINED"
        else:
            change = "UNCHANGED"
        concepts.append(
            ConceptFinding(
                concept_id=t.code,
                model_version=DIAGNOSTIC_VERSION,
                topic_id=t.id,
                topic_code=t.code,
                topic_name=t.name,
                module_title=t.unit.title if t.unit else "General",
                diagnosis_state=diag,
                estimated_mastery=round(st.p_known, 4) if st else 0.0,
                evidence_count=len(t_attempts),
                independent_successes=st.independent_success_count if st else 0,
                trend=_trend([a.is_correct for a in t_attempts]),
                first_score=first_score,
                latest_score=latest_score,
                change=change,
                supporting_attempt_ids=[a.id for a in t_attempts][-5:],
                recommended_priority="FOCUSED_REASSESSMENT" if diag == "NEEDS_ATTENTION" else None,
            )
        )

    errors: List[ErrorFinding] = []
    for code, h in hits.items():
        d = h["d"]
        n = len(h["attempts"])
        distinct = len(h["activities"])
        top_topic_id = max(h["topic_ids"], key=h["topic_ids"].get) if h["topic_ids"] else None
        topic_attempts = by_topic.get(top_topic_id, []) if top_topic_id else []
        latest = topic_attempts[-1] if topic_attempts else None
        if latest is not None and latest.is_correct:
            status = "IMPROVED"
        elif latest is not None and latest.id in h["attempts"]:
            status = "PERSISTENT"
        else:
            status = "PENDING"
        if n >= 2 and distinct >= 2:
            state, conf = "POSSIBLE_MISCONCEPTION", "moderate"
        elif n >= 2:
            state, conf = "RECURRING_ERROR", "low"
        else:
            state, conf = "ONE_OFF_ERROR", "low"
        errors.append(
            ErrorFinding(
                concept_id=topic_by_id[top_topic_id].code if top_topic_id in topic_by_id else None,
                model_version=DIAGNOSTIC_VERSION,
                rule_code=code,
                name=d["name"],
                category=d.get("category"),
                topic_code=topic_by_id[top_topic_id].code if top_topic_id in topic_by_id else None,
                diagnosis_state=state,
                occurrences=n,
                distinct_activities=distinct,
                confidence=conf,
                explanation=d["explanation"],
                suggested_remedy=d["suggested_remedy"],
                supporting_attempt_ids=h["attempts"],
                reassessment_status=status,
                faculty_review=reviews[code].decision if code in reviews else None,
                faculty_note=reviews[code].note if code in reviews else None,
            )
        )
    order = {"POSSIBLE_MISCONCEPTION": 0, "RECURRING_ERROR": 1, "ONE_OFF_ERROR": 2}
    errors.sort(key=lambda e: (order[e.diagnosis_state], -e.occurrences))

    # Latest score per activity -> assessment score (kept separate from mastery).
    latest_score: Dict[int, float] = {}
    for a in attempts:
        latest_score[a.activity_id] = a.score
    score = round(sum(latest_score.values()) / len(latest_score), 1) if latest_score else None

    priorities: List[NextPriority] = []
    flagged = [c for c in concepts if c.diagnosis_state == "NEEDS_ATTENTION"]
    flagged.sort(key=lambda c: c.estimated_mastery)
    for c in flagged[:3]:
        priorities.append(
            NextPriority(
                topic_code=c.topic_code,
                topic_name=c.topic_name,
                priority="FOCUSED_REASSESSMENT",
                reason=f"{c.evidence_count} attempt(s) with repeated failures and estimated mastery {c.estimated_mastery:.0%}.",
            )
        )
    for e in errors:
        if e.faculty_review != "DISMISSED" and e.diagnosis_state == "POSSIBLE_MISCONCEPTION" and e.topic_code and all(p.topic_code != e.topic_code for p in priorities):
            tn = next((c.topic_name for c in concepts if c.topic_code == e.topic_code), e.topic_code)
            priorities.append(
                NextPriority(
                    topic_code=e.topic_code,
                    topic_name=tn,
                    priority="CONFIRM_MISCONCEPTION",
                    reason=f"'{e.name}' appeared in {e.occurrences} attempts across {e.distinct_activities} tasks.",
                )
            )

    return KnowledgeGapReport(
        learner_id=learner_id,
        generated_at=datetime.now(timezone.utc),
        diagnostic_version=DIAGNOSTIC_VERSION,
        attempt_count=len(attempts),
        assessment_score=score,
        concepts=concepts,
        errors=errors,
        next_priorities=priorities[:5],
    )
