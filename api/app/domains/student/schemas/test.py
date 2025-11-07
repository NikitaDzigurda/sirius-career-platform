"""Pydantic schemas for student-facing test APIs."""

from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, Field, validator


class TestListItem(BaseModel):
    """Lightweight representation of an active test."""

    slug: str = Field(..., description="Идентификатор теста")
    name: str = Field(..., description="Название теста")

    class Config:
        from_attributes = True


class QuestionItem(BaseModel):
    """Question representation exposed to students."""

    id: int
    text: str
    order: int
    type: str
    config: dict

    class Config:
        from_attributes = True


class TestQuestionsResponse(BaseModel):
    """Detailed test payload for passing."""

    slug: str
    name: str
    description: Optional[str]
    questions: List[QuestionItem]


class AnswerSubmission(BaseModel):
    """A single answer provided by the client."""

    question_id: int = Field(..., description="Идентификатор вопроса")
    answer_value: Any = Field(..., description="Ответ пользователя")


class TestSubmissionRequest(BaseModel):
    """Payload with all answers for a test."""

    answers: List[AnswerSubmission] = Field(..., min_items=1)

    @validator("answers")
    def validate_unique_questions(cls, answers: List[AnswerSubmission]) -> List[AnswerSubmission]:
        question_ids = [answer.question_id for answer in answers]
        if len(question_ids) != len(set(question_ids)):
            raise ValueError("Каждый вопрос должен иметь только один ответ")
        return answers


class TestResultSummary(BaseModel):
    """Short info about a completed test."""

    result_id: int = Field(..., alias="id")
    test_slug: str
    test_name: str
    scores: dict
    completed_at: datetime

    class Config:
        from_attributes = True
        populate_by_name = True


class TestSubmissionResponse(BaseModel):
    """Response after successful submission."""

    result_id: int
    test_slug: str
    test_name: str
    scores: dict
    created_at: datetime


class TestResultDetailResponse(BaseModel):
    """Full information about a stored result."""

    result_id: int = Field(..., alias="id")
    test_slug: str
    test_name: str
    scores: dict
    raw_data: dict
    created_at: datetime

    class Config:
        from_attributes = True
        populate_by_name = True

