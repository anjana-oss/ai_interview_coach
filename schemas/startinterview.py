from pydantic import BaseModel

class StartInterviewRequest(BaseModel):
    resume_id: int
    role: str
    experience_level: str
    difficulty: str
    personality: str