from datetime import datetime

from pydantic import BaseModel


class DocumentOut(BaseModel):
    id: str
    original_name: str
    file_type: str
    file_size: int
    status: str
    progress: int = 0
    progress_message: str | None = None
    error_message: str | None = None
    question_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class DocumentListOut(BaseModel):
    data: list[DocumentOut]
    total: int
