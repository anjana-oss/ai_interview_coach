from sqlmodel import SQLModel,Field

class Questions(SQLModel,table=True):
    id:int|None=Field(default=None,primary_key=True)
    session_id:int
    question_text:str
    topic:str
    difficulty:str
