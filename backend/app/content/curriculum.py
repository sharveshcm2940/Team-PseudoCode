"""
Web and Mobile Application Development curriculum structure.

Uses `ml_models.course_topics` as the single authoritative source of truth for
course, module, concept IDs, and prerequisite relationships so the backend and ML
subsystem never define conflicting topic identifiers.
"""

from typing import Any, Dict, List

from ml_models.course_topics import (
    COURSE_TAXONOMY,
    MVP_CONCEPT_IDS,
    PROPOSED_COURSE_ID,
    PROPOSED_COURSE_NAME,
    PROPOSED_MODULES,
)


def build_web_mobile_curriculum() -> List[Dict[str, Any]]:
    """Construct unit-by-unit curriculum metadata from `ml_models.course_topics`."""
    curriculum: List[Dict[str, Any]] = []
    order_counter = 1

    for module_num in sorted(PROPOSED_MODULES.keys()):
        module_name = PROPOSED_MODULES[module_num]
        module_concepts = COURSE_TAXONOMY.get_by_module(module_num)
        concepts_payload: List[Dict[str, Any]] = []

        for concept in module_concepts:
            concepts_payload.append(
                {
                    "code": concept.concept_id,
                    "name": concept.display_name,
                    "description": (
                        f"Covers {', '.join(concept.sub_concepts)}."
                        if concept.sub_concepts
                        else concept.display_name
                    ),
                    "difficulty_level": "Beginner" if module_num <= 3 else ("Intermediate" if module_num <= 8 else "Advanced"),
                    "order_index": order_counter,
                    "is_mvp": concept.is_mvp,
                    "prerequisites": list(concept.prerequisites),
                }
            )
            order_counter += 1

        curriculum.append(
            {
                "unit": module_num,
                "name": module_name,
                "category": "MVP Core" if any(c.is_mvp for c in module_concepts) else "Extended Curriculum",
                "concepts": concepts_payload,
            }
        )

    return curriculum


WEB_MOBILE_CURRICULUM: List[Dict[str, Any]] = build_web_mobile_curriculum()

__all__ = [
    "MVP_CONCEPT_IDS",
    "PROPOSED_COURSE_ID",
    "PROPOSED_COURSE_NAME",
    "WEB_MOBILE_CURRICULUM",
    "build_web_mobile_curriculum",
]
