from datetime import datetime

from pydantic import BaseModel


class QuestionSummary(BaseModel):
    id: str
    question_type: str
    question_text: str
    order_index: int

    class Config:
        from_attributes = True


from typing import Any


class QuestionDetail(BaseModel):
    id: str
    document_id: str
    question_type: str
    question_text: str
    options: Any | None = None
    page: int | None = None
    image_indexes: str | None = None
    order_index: int
    created_at: datetime

    class Config:
        from_attributes = True


class QuestionListOut(BaseModel):
    data: list[QuestionDetail]
    total: int
