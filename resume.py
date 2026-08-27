from sqlmodel import SQLModel, Field
from datetime import datetime


class Resume(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)

    user_id: int = Field(foreign_key="user.id")

    filename: str
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = True