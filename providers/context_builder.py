from sqlmodel import Session, select

from models.interview_session import InterviewSession
from models.question import Questions
from models.answer import Answer


def build_context(session: Session, interview_id: int):

    interview = session.get(InterviewSession, interview_id)

    statement = (
        select(Questions)
        .where(Questions.session_id == interview_id)
        .order_by(Questions.id.desc())
    )

    question = session.exec(statement).first()

    statement = (
        select(Answer)
        .where(Answer.question_id == question.id)
        .order_by(Answer.id.desc())
    )

    answer = session.exec(statement).first()
    print(question.id)
    print(answer)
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

Instructions
------------
Ask ONE follow-up technical interview question.

The question should:
- Match the candidate's experience level.
- Match the interview difficulty.
- Match the interviewer personality.
- Focus on the candidate's weakness.
- Do not repeat the previous question.
- Return ONLY the question.
"""

    return context