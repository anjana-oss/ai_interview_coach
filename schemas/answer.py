from pydantic import BaseModel


class AnswerSchema(BaseModel):
    question_id: int
    answer_text: str
