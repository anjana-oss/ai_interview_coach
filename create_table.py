from sqlmodel import SQLModel
from models.user import User
from models.interview_session import InterviewSession
from models.question import Questions
from models.answer import Answer
from database import engine

SQLModel.metadata.create_all(engine)
