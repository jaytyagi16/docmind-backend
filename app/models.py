"""The shape of the data the API receives and returns."""
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, Field, StringConstraints

from app.config import TOP_K
from app.qa import Citation


class DocumentInfo(BaseModel):
    id: UUID
    filename: str
    page_count: int | None  # known once the document is ready
    status: Literal["processing", "ready", "failed"]
    error: str | None
    created_at: datetime


class Question(BaseModel):
    question: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)
    ]
    document_ids: list[UUID] | None = None  # None searches all documents
    k: int = Field(default=TOP_K, ge=1, le=10)


class AnswerWithSources(BaseModel):
    answer: str
    citations: list[Citation]
