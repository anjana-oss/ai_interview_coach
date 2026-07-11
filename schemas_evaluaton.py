from pydantic import BaseModel

class EvaluationResponse(BaseModel):
    score: int
    strength: list[str]
    weakness: list[str]
    improvement: list[str]
    ideal_answer: str
    feedback: str