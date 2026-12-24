from sqlmodel import SQLModel
from models.user import User
from models.interview_session import InterviewSession
from models.question import Questions
from models.answer import Answer
from database import engine
from models.llm_log import LLMUsageLog  # adjust import path if you put it in models.py
from resume import Resume

SQLModel.metadata.create_all(engine)
