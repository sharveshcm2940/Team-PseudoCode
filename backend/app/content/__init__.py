"""
Content package exporting Web and Mobile Application Development curriculum,
diagnostic rule adapters, and seed data.
"""

from app.content.curriculum import (
    MVP_CONCEPT_IDS,
    PROPOSED_COURSE_ID,
    PROPOSED_COURSE_NAME,
    WEB_MOBILE_CURRICULUM,
)
from app.content.seed_data import seed_initial_content
from app.content.web_misconceptions import get_default_web_rules

__all__ = [
    "MVP_CONCEPT_IDS",
    "PROPOSED_COURSE_ID",
    "PROPOSED_COURSE_NAME",
    "WEB_MOBILE_CURRICULUM",
    "get_default_web_rules",
    "seed_initial_content",
]
