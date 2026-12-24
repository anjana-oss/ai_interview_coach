from fastapi import FastAPI
from sqlmodel import select, Session
from models.user import User
import bcrypt
from database import engine
from schemas.user import Signup
from schemas.user import Login
from schemas.answer import AnswerSchema
from models.answer import Answer
from jose import jwt
from models.interview_session import InterviewSession
from services.ai_service import generate_question
from models.question import Questions
from services.ai_service import evaluate_answer
from providers.gemini_provider import generate_followup_question
from providers.context_builder import build_context
import os
from dotenv import load_dotenv
from fastapi import APIRouter, UploadFile, File, Depends
import shutil
from pathlib import Path
from providers.gemini_provider import generate_interview_summary
from providers.context_builder import build_context
from fastapi import Header, HTTPException, Request
import time
from resume import Resume
from sqlmodel import Session, select
from schemas.startinterview import StartInterviewRequest
from datetime import datetime
from fastapi.responses import JSONResponse

load_dotenv()
from ragengine.rag import (
    extract_pdf_text,
    chunk_text,
    create_embeddings,
    generate_resume_question,
    create_query_embedding,
)
from ragengine.vecordb import store_embeddings, retrieve_chunks_hybrid

app = FastAPI()

from routers.interview import router as interview_router
app.include_router(interview_router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


ALGORITHM = "HS256"
SECRET_KEY = os.environ["SECRET_KEY"]


request_history = {}


def check_rate_limit(user_id):
    current_time = time.time()

    if user_id not in request_history:
        request_history[user_id] = []

    request_history[user_id] = [
        timestamp
        for timestamp in request_history[user_id]
        if current_time - timestamp < 60
    ]

    if len(request_history[user_id]) >= 10:
        raise HTTPException(
            status_code=429, detail="Too many requests. Please try again later."
        )

    request_history[user_id].append(current_time)


def create_token(email, user_id):
    payload = {"email": email, "user_id": user_id}
    token = jwt.encode(payload, SECRET_KEY, ALGORITHM)
    return token


def verify_token(token):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except:
        return None


def get_current_user(authorization: str | None = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header missing")

    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = authorization.split(" ")[1]
    payload = verify_token(token)

    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return payload


@app.post("/signup")
def signup(user: Signup):
    with Session(engine) as session:
        statement = select(User).where(User.email == user.email)
        found_user = session.exec(statement).first()

        if found_user:
            return {"message": "signup not possible"}
        hashed_password = bcrypt.hashpw(
            user.password.encode(), bcrypt.gensalt()
        ).decode()
        new_user = User(
            username=user.username, email=user.email, password=hashed_password
        )
        session.add(new_user)
        session.commit()
        return {"message": "detaild addedd successfully"}


@app.post("/login")
def login(user: Login):
    with Session(engine) as session:
        statement = select(User).where(User.email == user.email)
        found_user = session.exec(statement).first()

        if not found_user:
            raise HTTPException(status_code=404, detail="user not found")

        if not bcrypt.checkpw(user.password.encode(), found_user.password.encode()):
            raise HTTPException(status_code=401, detail="login failed")

        token = create_token(found_user.email, found_user.id)
        return {"message": "login successful", "token": token}


@app.post("/start-interview")
def interview(
    new_session: StartInterviewRequest, current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]
    check_rate_limit(user_id)
    with Session(engine) as session:
        resume_statement = select(Resume).where(
            Resume.id == new_session.resume_id,
            Resume.user_id == current_user["user_id"],
            Resume.is_active == True,
        )

        resume = session.exec(resume_statement).first()

        if not resume:
            raise HTTPException(
                status_code=404, detail="Resume not found or not active"
            )
        interview = InterviewSession(
            user_id=current_user["user_id"],
            role=new_session.role,
            experience_level=new_session.experience_level,
            difficulty=new_session.difficulty,
            status="started",
            duration=0,
            personality=new_session.personality,
            current_question=None,
            resume_id=new_session.resume_id,
            started_at=datetime.utcnow(),
        )
        initial_query = f"{new_session.role} {new_session.experience_level} {new_session.difficulty}"
        resume_chunks = retrieve_chunks_hybrid(
        initial_query,
        create_query_embedding(initial_query),
        current_user["user_id"],
        new_session.resume_id,
        top_k=5,
    )

        session.add(interview)
        session.commit()
        session.refresh(interview)

        query = f"""
           Generate an interview question for a {new_session.role}
           candidate with {new_session.experience_level} experience,
                     at {new_session.difficulty} difficulty level.
            """

        query_embedding = create_query_embedding(query)
        resume_chunks = retrieve_chunks_hybrid(query,
            query_embedding, current_user["user_id"], new_session.resume_id, top_k=5
        )

        question = generate_resume_question(
            new_session.role,
            new_session.experience_level,
            new_session.difficulty,
            new_session.personality,
            resume_chunks,
        )

        new_question = Questions(
            session_id=interview.id,
            question_text=str(question),
            topic=new_session.role,
            difficulty=new_session.difficulty,
        )

        session.add(new_question)
        session.commit()
        session.refresh(new_question)
        interview.current_question = new_question.id
        session.add(interview)
        session.commit()
        session.refresh(interview)

        return {
            "message": "interview strated",
            "question_id": new_question.id,
            "question": question,
            "session_id": interview.id,
        }


@app.post("/submit-answer")
def submit(answer: AnswerSchema, current_user: dict = Depends(get_current_user)):

    with Session(engine) as session:
        user_id = current_user["user_id"]
        check_rate_limit(user_id)
        statement = (
            select(Questions)
            .join(InterviewSession, Questions.session_id == InterviewSession.id)
            .where(
                Questions.id == answer.question_id, InterviewSession.user_id == user_id
            )
        )
        question = session.exec(statement).first()
        if question is None:
            raise HTTPException(status_code=404, detail="Question not found")

        evaluation = evaluate_answer(question.question_text, answer.answer_text)
        new_answer = Answer(
            question_id=answer.question_id,
            score=evaluation.score,
            feedback=evaluation.feedback,
            strength=str(evaluation.strength),
            weakness=str(evaluation.weakness),
            improvement=str(evaluation.improvement),
            ideal_answer=evaluation.ideal_answer,
            answer_text=answer.answer_text,
            response_time=12.5,
        )

        session.add(new_answer)
        session.commit()
        session.refresh(new_answer)
        statement = select(InterviewSession).where(
            InterviewSession.id == question.session_id
        )
        interview = session.exec(statement).first()
        if interview is None:
            return {"error"}

        query_embedding = create_query_embedding(question.question_text)
        resume_chunks = retrieve_chunks_hybrid(question.question_text,
            query_embedding, user_id, interview.resume_id, top_k=5
        )

        context = build_context(
            session=session, interview_id=interview.id, resume_chunks=resume_chunks
        )

        if evaluation.score >= 8:
            next_difficulty = "hard"
        elif evaluation.score >= 5:
            next_difficulty = "medium"
        else:
            next_difficulty = "easy"

        adaptive_context = f"""
        Previous interview context:
        {context}

        The candidate scored {evaluation.score}/10 on the previous question.

        Generate the next interview question with difficulty: {next_difficulty}.

        If the score is 8-10, make it harder.
        If the score is 5-7, keep it around medium difficulty.
        If the score is 0-4, make it easier.

        Return only the interview question.
        """

        followup_question = generate_followup_question(adaptive_context)
        new_question = Questions(
            session_id=interview.id,
            question_text=str(followup_question),
            topic=interview.role,
            difficulty=next_difficulty,
        )

        session.add(new_question)
        session.commit()

        return {
            "evaluation": evaluation,
            "followup_question": followup_question,
            "question_id": new_question.id,
        }


@app.get("/interview-summary/{session_id}")
def summary(session_id: int, current_user: dict = Depends(get_current_user)):
    with Session(engine) as session:
        statement = select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.user_id == current_user["user_id"],
        )

        interview = session.exec(statement).first()

        if not interview:
            raise HTTPException(status_code=404, detail="Interview session not found")
        statement = select(Questions).where(Questions.session_id == session_id)
        questions = session.exec(statement).all()

        total_score = 0
        highest_score = 0
        lowest_score = 10
        questions_answered = 0
        average_score = 0

        for question in questions:
            statement = select(Answer).where(Answer.question_id == question.id)
            answer = session.exec(statement).first()

            if answer:
                total_score += answer.score
                questions_answered += 1

                if answer.score > highest_score:
                    highest_score = answer.score

                if answer.score < lowest_score:
                    lowest_score = answer.score

        if questions_answered > 0:
            average_score += total_score / questions_answered
        else:
            average_score = 0
        summary_context = f"""
        Interview Summary

        Questions answered: {questions_answered}
        Average score: {average_score}
        Highest score: {highest_score}
        Lowest score: {lowest_score}

        Candidate performance:
            """
        for question in questions:
            statement = select(Answer).where(Answer.question_id == question.id)
            answer = session.exec(statement).first()
            if answer:
                summary_context += f"""
                Question: {question.question_text}
                nswer: {answer.answer_text}
                Score: {answer.score}
                Strength: {answer.strength}
                Weakness: {answer.weakness}
                Improvement: {answer.improvement}
                Ideal Answer: {answer.ideal_answer}"""

            if questions_answered > 0:
                ai_summary = generate_interview_summary(summary_context)
            else:
                ai_summary = None
            return {
                "questions_answered": questions_answered,
                "average_score": average_score,
                "hghest_score": highest_score,
                "lowest_score": lowest_score,
                "ai_summary": ai_summary,
            }


@app.post("/upload_resume")
async def upload_resume(
    file: UploadFile = File(...), current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]

    with Session(engine) as session:

        resume = Resume(user_id=user_id, filename=file.filename)

        session.add(resume)
        session.commit()
        session.refresh(resume)

        save_path = Path("uploads") / file.filename
        save_path.parent.mkdir(exist_ok=True)

        with open(save_path, "wb") as buffer:
            buffer.write(await file.read())

        resume_text = extract_pdf_text(str(save_path))
        resume_chunks = chunk_text(resume_text)
        embeddings = create_embeddings(resume_chunks)

        store_embeddings(resume_chunks, embeddings, user_id, resume.id)

    return {
        "message": "Resume uploaded successfully",
        "resume_id": resume.id,
        "filename": resume.filename,
        "chunks": len(resume_chunks),
    }


@app.get("/my-resumes")
def my_resumes(current_user: dict = Depends(get_current_user)):
    with Session(engine) as session:

        statement = select(Resume).where(
            Resume.user_id == current_user["user_id"], Resume.is_active == True
        )

        resumes = session.exec(statement).all()

        return [
            {
                "id": resume.id,
                "filename": resume.filename,
                "uploaded_at": resume.uploaded_at,
                "is_active": resume.is_active,
            }
            for resume in resumes
        ]


@app.put("/resume/{resume_id}/activate")
def activate_resume(resume_id: int, current_user: dict = Depends(get_current_user)):
    with Session(engine) as session:

        statement = select(Resume).where(
            Resume.id == resume_id, Resume.user_id == current_user["user_id"]
        )

        resume = session.exec(statement).first()

        if not resume:
            raise HTTPException(
                status_code=404, detail="Resume not found or not active"
            )

        active_statement = select(Resume).where(
            Resume.user_id == current_user["user_id"], Resume.is_active == True
        )

        active_resumes = session.exec(active_statement).all()

        for active_resume in active_resumes:
            active_resume.is_active = False
            session.add(active_resume)

        resume.is_active = True
        session.add(resume)

        session.commit()
        session.refresh(resume)

        return {
            "message": "Resume activated successfully",
            "resume_id": resume.id,
            "filename": resume.filename,
            "is_active": resume.is_active,
        }


@app.post("/end-interview")
def end_interview(session_id: int, current_user: dict = Depends(get_current_user)):
    with Session(engine) as session:

        statement = select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.user_id == current_user["user_id"],
        )

        interview = session.exec(statement).first()

        if not interview:
            raise HTTPException(status_code=404, detail="Interview session not found")

        if interview.status == "completed":
            raise HTTPException(status_code=400, detail="Interview already completed")

        end_time = datetime.utcnow()
        duration = int((end_time - interview.started_at).total_seconds())
        interview.duration = duration
        interview.status = "completed"

        session.add(interview)
        session.commit()
        session.refresh(interview)

        return {
            "message": "Interview ended successfully",
            "session_id": interview.id,
            "status": interview.status,
        }




@app.get("/")
def root():
    return {
        "project": "AI Interview Coach",
        "status": "online",
        "docs": "/docs"
    }