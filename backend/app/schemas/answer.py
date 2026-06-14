from datetime import datetime

from pydantic import BaseModel


class AnswerOut(BaseModel):
    id: str
    question_id: str
    source: str
    content: str
    explanation: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True
