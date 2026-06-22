from sqlmodel import SQLModel,Field

class Answer(SQLModel,table=True):
    id:int|None=Field(default=None,primary_key=True)
    question_id:int
    question_text:str
    score:float
    feedback:str
    answer_text:str
    response_time:float
    
