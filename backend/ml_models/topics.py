"""
Course Topics Compatibility Exports.

Re-exports the Web and Mobile Application Development topic taxonomy
defined in `ml_models.course_topics`.
"""

from ml_models.course_topics import (
    CONCEPT_CATALOG,
    COURSE_TAXONOMY,
    CourseConcept,
    CourseTaxonomy,
    MVP_CONCEPT_IDS,
    PROPOSED_COURSE_ID,
    PROPOSED_COURSE_NAME,
    PROPOSED_MODULES,
    get_concept,
    get_module_concepts,
    get_prerequisites,
    is_valid_concept,
    list_concepts,
    list_mvp_concepts,
)

__all__ = [
    "CONCEPT_CATALOG",
    "COURSE_TAXONOMY",
    "CourseConcept",
    "CourseTaxonomy",
    "MVP_CONCEPT_IDS",
    "PROPOSED_COURSE_ID",
    "PROPOSED_COURSE_NAME",
    "PROPOSED_MODULES",
    "get_concept",
    "get_module_concepts",
    "get_prerequisites",
    "is_valid_concept",
    "list_concepts",
    "list_mvp_concepts",
]
