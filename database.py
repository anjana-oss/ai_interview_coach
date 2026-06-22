from sqlmodel import create_engine

DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/ai_inerview_coach"
engine = create_engine(DATABASE_URL)
