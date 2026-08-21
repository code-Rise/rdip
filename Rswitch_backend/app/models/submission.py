from datetime import datetime
from typing import Optional

from sqlalchemy import Column, JSON
from sqlmodel import Field, SQLModel

from app.models.enums import SubmissionResult


class Submission(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    participant_id: int = Field(foreign_key="participant.id", index=True)
    template_id: Optional[int] = Field(default=None, foreign_key="ingestiontemplate.id")
    period: str
    filename: str
    storage_key: str
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)
    uploaded_by: str = ""
    result: SubmissionResult
    error_count: int = 0
    errors: list = Field(default_factory=list, sa_column=Column(JSON))
