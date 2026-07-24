from datetime import datetime
from typing import Optional

from sqlmodel import SQLModel, Field


class InterviewSummary(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    interview_id: int = Field(foreign_key="interviewsession.id")

    overall_summary: str

    strengths: str
    weaknesses: str
    recommendations: str

    overall_score: float

    created_at: datetime = Field(default_factory=datetime.utcnow)