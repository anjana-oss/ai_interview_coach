from pydantic import BaseModel,EmailStr

class Signup(BaseModel):
    username:str
    email:str
    password:str
    
class Login(BaseModel):
    email:str
    password:str