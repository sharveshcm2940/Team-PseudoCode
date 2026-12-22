"""
Problem schemas adapter bridging Activity entities to client workspace format.
"""

from typing import List, Optional
from pydantic import BaseModel, ConfigDict


class TestCaseItem(BaseModel):
    id: int
    input: str
    expected_output: str
    is_hidden: bool = False
    explanation: Optional[str] = None


class QuestionOption(BaseModel):
    id: str
    text: str


class QuestionSpec(BaseModel):
    """Public part of a question. The answer key is never included."""

    format: str  # mcq | multi_select | output_prediction | debugging | scenario
    multi: bool = False
    options: List[QuestionOption] = []


class ProblemSummary(BaseModel):
    id: int
    concept_id: int
    concept_code: Optional[str] = None
    title: str
    slug: str
    difficulty: str
    is_active: bool
    activity_type: str = "coding_exercise"
    model_config = ConfigDict(from_attributes=True)


class ProblemDetail(BaseModel):
    id: int
    concept_id: int
    concept_code: Optional[str] = None
    title: str
    slug: str
    difficulty: str
    language: str = "html"
    description_md: str
    starter_code: str = ""
    # Compatibility alias retained for existing frontend WorkspacePage readers
    starter_code_java: str = ""
    sample_test_cases: List[TestCaseItem]
    is_active: bool
    activity_type: str = "coding_exercise"
    question: Optional[QuestionSpec] = None
    model_config = ConfigDict(from_attributes=True)
