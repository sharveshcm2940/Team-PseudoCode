"""
Team 2 ML Subsystem for IITPals (Web and Mobile Application Development).

Exposes database-independent, framework-agnostic ML components:
- Course concept taxonomy (`course_topics`, `topics`)
- Bayesian Knowledge Tracing (`bkt`)
- Web & Mobile rule-based error diagnosis (`error_diagnosis`)
- Feature engineering and evidence aggregation (`feature_engineering`)
- Explainable diagnostic inference & reassessment comparison (`diagnostic_inference`)
- Team 3 learning priority handoff (`intervention`)
- Bounded local Ollama tutor helper (`llm_tutor`)
- Backend contract adapters (`adapters`)
- Structured ML schemas (`schemas`) and dataset annotation plan (`dataset_schema`)
"""

from ml_models.bkt import (
    BKTResult,
    BayesianKnowledgeTracer,
    DEFAULT_CONCEPT_PARAMETERS,
    LearnerConceptState,
    SkillParameters,
    bkt_engine,
)
from ml_models.course_topics import (
    CONCEPT_CATALOG,
    COURSE_TAXONOMY,
    CourseConcept,
    CourseTaxonomy,
    MVP_CONCEPT_IDS,
    PROPOSED_COURSE_ID,
    PROPOSED_COURSE_NAME,
    get_concept,
    is_valid_concept,
    list_concepts,
    list_mvp_concepts,
)
from ml_models.diagnostic_inference import (
    DiagnosticInferenceEngine,
    DiagnosticThresholds,
    MODEL_VERSION,
    diagnostic_inference_engine,
)
from ml_models.error_diagnosis import (
    DiagnosisClassification,
    DiagnosticResult,
    DiagnosticRule,
    ErrorCategory,
    ProgrammingErrorDiagnoser,
    Severity,
    WEB_DIAGNOSTIC_RULES,
    error_diagnoser,
)
from ml_models.feature_engineering import (
    aggregate_concept_features,
    extract_concept_features,
    extract_single_concept_features,
    validate_evidence_event,
    validate_evidence_stream,
)
from ml_models.intervention import (
    InterventionResult,
    InterventionSelector,
    InterventionType,
    LearningPriorityPlanner,
    intervention_selector,
    learning_priority_planner,
)
from ml_models.llm_tutor import LLMTutor, TutorError, TutorResponse, llm_tutor
from ml_models.schemas import (
    AssessmentEvidenceEvent,
    ConceptDiagnosticOutput,
    ConceptFeatures,
    DiagnosisState,
    LearningPriorityRecommendation,
    ReassessmentComparison,
    ReassessmentStatus,
)

__all__ = [
    "AssessmentEvidenceEvent",
    "BKTResult",
    "BayesianKnowledgeTracer",
    "CONCEPT_CATALOG",
    "COURSE_TAXONOMY",
    "ConceptDiagnosticOutput",
    "ConceptFeatures",
    "CourseConcept",
    "CourseTaxonomy",
    "DEFAULT_CONCEPT_PARAMETERS",
    "DiagnosisClassification",
    "DiagnosisState",
    "DiagnosticInferenceEngine",
    "DiagnosticResult",
    "DiagnosticRule",
    "DiagnosticThresholds",
    "ErrorCategory",
    "InterventionResult",
    "InterventionSelector",
    "InterventionType",
    "LLMTutor",
    "LearnerConceptState",
    "LearningPriorityPlanner",
    "LearningPriorityRecommendation",
    "MODEL_VERSION",
    "MVP_CONCEPT_IDS",
    "PROPOSED_COURSE_ID",
    "PROPOSED_COURSE_NAME",
    "ProgrammingErrorDiagnoser",
    "ReassessmentComparison",
    "ReassessmentStatus",
    "Severity",
    "SkillParameters",
    "TutorError",
    "TutorResponse",
    "WEB_DIAGNOSTIC_RULES",
    "aggregate_concept_features",
    "bkt_engine",
    "diagnostic_inference_engine",
    "error_diagnoser",
    "extract_concept_features",
    "extract_single_concept_features",
    "get_concept",
    "intervention_selector",
    "is_valid_concept",
    "learning_priority_planner",
    "list_concepts",
    "list_mvp_concepts",
    "llm_tutor",
    "validate_evidence_event",
    "validate_evidence_stream",
]
