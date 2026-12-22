"""
Misconception Diagnosis Module (Web and Mobile Application Development).

Evaluates student cognitive bugs across attempts using rules sourced from
`ml_models.error_diagnosis.WEB_DIAGNOSTIC_RULES`.
CRITICAL INVARIANT: A single mistake is NEVER treated as a confirmed misconception.
Requires repeated evidence accumulation across attempts to confirm.
"""

from datetime import datetime, timezone
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from app.intelligence.error_classifier import ClassifiedError
from ml_models.error_diagnosis import WEB_DIAGNOSTIC_RULES


class MisconceptionStatus(str):
    CANDIDATE = "candidate"     # Observed once; unconfirmed hypothesis
    CONFIRMED = "confirmed"     # Repeatedly demonstrated across attempts (>= threshold)
    RESOLVED = "resolved"       # Successfully fixed on subsequent attempts


class MisconceptionRecord(BaseModel):
    """Tracks a student's misconception lifecycle with objective evidence."""

    rule_code: str
    name: str
    concept_id: str = "general"
    status: str = MisconceptionStatus.CANDIDATE
    observation_count: int = 1
    evidence_trail: List[str] = Field(default_factory=list)
    first_observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    explanation: str
    suggested_remedy: str


def _build_rules_catalog() -> Dict[str, Dict[str, str]]:
    catalog: Dict[str, Dict[str, str]] = {}
    for rule in WEB_DIAGNOSTIC_RULES:
        catalog[rule.error_code] = {
            "name": rule.title,
            "concept_id": rule.concept_id,
            "explanation": rule.explanation,
            "remedy": rule.suggested_action,
        }
    return catalog


class CognitiveMisconceptionDiagnoser:
    """
    Diagnoses underlying Web & Mobile cognitive traps from practical error signatures.
    Implements an evidence accumulator:
      - Count = 1: Candidate Misconception (requires corroboration)
      - Count >= 2: Confirmed Misconception (promoted for targeted intervention)
    """

    CONFIRMATION_THRESHOLD = 2
    RULES_CATALOG: Dict[str, Dict[str, str]] = _build_rules_catalog()

    def __init__(self):
        self.history: Dict[str, MisconceptionRecord] = {}

    def get_confirmed_misconceptions(
        self, history: Optional[Dict[str, MisconceptionRecord]] = None
    ) -> List[MisconceptionRecord]:
        """Returns all confirmed misconceptions (observed >= threshold times)."""
        hist = history if history is not None else self.history
        return [rec for rec in hist.values() if rec.status == MisconceptionStatus.CONFIRMED]

    def get_candidate_misconceptions(
        self, history: Optional[Dict[str, MisconceptionRecord]] = None
    ) -> List[MisconceptionRecord]:
        """Returns all candidate unconfirmed misconceptions (observed 1 time)."""
        hist = history if history is not None else self.history
        return [rec for rec in hist.values() if rec.status == MisconceptionStatus.CANDIDATE]

    @classmethod
    def evaluate_errors(
        cls,
        classified_errors: List[ClassifiedError],
        existing_history: Optional[Dict[str, MisconceptionRecord]] = None,
    ) -> Dict[str, MisconceptionRecord]:
        """
        Processes current classified errors and updates the student's cognitive state.
        Promotes candidates to confirmed ONLY when evidence count >= 2.
        """
        history = existing_history.copy() if existing_history else {}
        now = datetime.now(timezone.utc)

        for err in classified_errors:
            rule_code = cls._map_error_to_rule(err)
            if not rule_code:
                continue

            rule_meta = cls.RULES_CATALOG.get(
                rule_code,
                {
                    "name": err.title,
                    "concept_id": err.concept_id,
                    "explanation": err.description,
                    "remedy": err.suggested_action,
                },
            )
            evidence_item = f"Input: {err.affected_test_input or 'code'} -> {err.title}"

            if rule_code in history:
                rec = history[rule_code]
                rec.observation_count += 1
                rec.last_observed_at = now
                if evidence_item not in rec.evidence_trail:
                    rec.evidence_trail.append(evidence_item)

                if rec.observation_count >= cls.CONFIRMATION_THRESHOLD:
                    rec.status = MisconceptionStatus.CONFIRMED
            else:
                history[rule_code] = MisconceptionRecord(
                    rule_code=rule_code,
                    name=rule_meta["name"],
                    concept_id=rule_meta.get("concept_id", "general"),
                    status=MisconceptionStatus.CANDIDATE,
                    observation_count=1,
                    evidence_trail=[evidence_item],
                    first_observed_at=now,
                    last_observed_at=now,
                    explanation=rule_meta["explanation"],
                    suggested_remedy=rule_meta["remedy"],
                )

        return history

    @classmethod
    def mark_resolved_misconceptions(
        cls,
        history: Dict[str, MisconceptionRecord],
        successful_run: bool,
    ) -> Dict[str, MisconceptionRecord]:
        """Marks active misconceptions as resolved when the student demonstrates clean independent mastery."""
        if not successful_run:
            return history

        for rec in history.values():
            if rec.status in (MisconceptionStatus.CANDIDATE, MisconceptionStatus.CONFIRMED):
                rec.status = MisconceptionStatus.RESOLVED

        return history

    @classmethod
    def _map_error_to_rule(cls, err: ClassifiedError) -> Optional[str]:
        """Maps classified errors to Web & Mobile rule codes."""
        if err.rule_code and err.rule_code in cls.RULES_CATALOG:
            return err.rule_code
        for rule in WEB_DIAGNOSTIC_RULES:
            if rule.category.value == err.category.value:
                return rule.error_code
        return None


misconception_diagnoser = CognitiveMisconceptionDiagnoser()


def get_default_diagnoser() -> CognitiveMisconceptionDiagnoser:
    """Returns the default singleton CognitiveMisconceptionDiagnoser instance."""
    return misconception_diagnoser
