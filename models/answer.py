from sqlmodel import SQLModel, Field


class Answer(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    question_id: int
    score: float
    feedback: str
    strength: str
    answer_text: str
    response_time: float
    ideal_answer: str
    weakness: str
    improvement: str
