from pydantic import BaseModel

class Interview(BaseModel):
    role:str
    experience_level:str
    difficulty:str
