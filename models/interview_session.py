from sqlmodel import SQLModel, Field
from datetime import datetime


class InterviewSession(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int
    resume_id: int
    role: str
    experience_level: str
    difficulty: str
    status: str
    duration: int
    personality: str
    current_question: int | None = None
    started_at: datetime
