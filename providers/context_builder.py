from sqlmodel import Session, select

from models.interview_session import InterviewSession
from models.question import Questions
from models.answer import Answer
from ragengine.vecordb import retrieve_chunks


def build_context(session: Session, interview_id: int,resume_chunks:list[str]):

    interview = session.get(InterviewSession, interview_id)
    if interview is None:
        raise ValueError("Interview session not found")

    statement = (
        select(Questions)
        .where(Questions.session_id == interview_id)
        .order_by(Questions.id.desc())
    )

    question = session.exec(statement).first()
    if question is None:
        raise ValueError("Question not found")

    statement = (
        select(Answer)
        .where(Answer.question_id == question.id)
        .order_by(Answer.id.desc())
    )

    answer = session.exec(statement).first()
    if answer is None:
        raise ValueError("Answer not found")
   
    context = f"""
You are a senior technical interviewer.

Candidate Details
-----------------
Role: {interview.role}
Experience Level: {interview.experience_level}
Difficulty: {interview.difficulty}
Personality: {interview.personality}

Previous Question
-----------------
{question.question_text}

Candidate Answer
----------------
{answer.answer_text}

Evaluation
----------
Score: {answer.score}

Strength:
{answer.strength}

Weakness:
{answer.weakness}

Improvement:
{answer.improvement}

Ideal Answer:
{answer.ideal_answer}

Resume context:
{chr(10).join(
    chunk.get("text") or chunk.get("content") or str(chunk)
    if isinstance(chunk, dict) else str(chunk)
    for chunk in resume_chunks
)}
Instructions
------------
You are an adaptive technical interviewer.

Generate ONE follow-up question based on:
1. The candidate's previous answer.
2. The evaluation of that answer.
3. The candidate's resume context.
4. The candidate's role and experience level.
5. The current interview difficulty.

Rules:
- If the candidate is strong, go deeper into the same concept.
- If the candidate is partially correct, ask a clarification or depth question.
- If the candidate is weak, ask a simpler question that tests the same underlying concept.
- Use the resume when it provides relevant project or technology context.
- Do not invent experience or technologies not present in the resume.
- Do not repeat a previous question.
- Ask exactly ONE technical interview question.
- Return ONLY the question.
"""

    return context