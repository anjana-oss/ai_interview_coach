from google import genai
from dotenv import load_dotenv
import os
import json
from schemas_evaluaton import EvaluationResponse
from google.genai import types
from providers.context_builder import build_context

load_dotenv()

api_key = os.getenv("GEMINI_KEY")

client = genai.Client(api_key=api_key) if api_key else None


PERSONALITIES = {
    "Friendly": """
You are a friendly technical interviewer.

- Make the candidate feel comfortable.
- Encourage them when appropriate.
- Ask questions politely.
- Maintain a conversational tone.
""",
    "Strict": """
You are a strict technical interviewer.

- Be direct and professional.
- Challenge the candidate.
- Do not give unnecessary praise.
- Expect technically accurate answers.
""",
    "FAANG": """
You are a senior software engineer interviewing for a FAANG company.

- Ask deep conceptual questions.
- Focus on problem solving and optimization.
- Expect clear reasoning.
- Challenge assumptions when appropriate.
""",
    "Startup CTO": """
You are the CTO of a fast-growing startup.

- Focus on practical software engineering.
- Ask about real-world trade-offs.
- Emphasize scalability and production systems.
- Evaluate engineering decisions.
""",
    "HR": """
You are an HR interviewer.

- Focus on behavioural questions.
- Evaluate communication and teamwork.
- Be professional and approachable.
- Ask situational questions.
""",
}


def generate_question(role, experience_level, difficulty, personality):
    if client is None:
        raise RuntimeError("GEMINI_KEY is not configured")

    personality_prompt = PERSONALITIES.get(personality, PERSONALITIES["Friendly"])

    prompt = f"""
Generate one {difficulty} interview question for a
{experience_level} {role}.

{personality_prompt}

Return only the question.
"""

    response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)

    return response.text


def generate_followup_question(context: str):
    if client is None:
        raise RuntimeError("GEMINI_KEY is not configured")

    response = client.models.generate_content(
        model="gemini-2.5-flash", contents=context
    )

    return response.text


def evaluate_answer(question, answer):
    if client is None:
        raise RuntimeError("GEMINI_KEY is not configured")

    prompt = f"""
You are a senior technical interviewer at a top product-based company.

Question:
{question}

Candidate's Answer:
{answer}

Evaluate the answer based on:

1. Technical accuracy
2. Completeness
3. Clarity of explanation
4. Depth of knowledge

Return ONLY valid JSON.

{{
    "score": 0,
    "strength": [
        ""
    ],
    "weakness": [
        ""
    ],
    "improvement": [
        ""
    ],
    "ideal_answer": "",
    "feedback": ""
}}

Do not write markdown.
Do not use ```json.
Return only the JSON object.
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=EvaluationResponse,
        ),
    )

    if response.parsed is None:
        raise ValueError("gemini didnt return any valid evaluation")

    return response.parsed


def generate_interview_summary(context: str):
    if client is None:
        raise RuntimeError("GEMINI_KEY is not configured")

    prompt = f"""
You are a senior technical interviewer.

Analyze the candidate's complete interview performance.

{context}

Return ONLY valid JSON with:

{{
    "overall_assessment": "",
    "strengths": [],
    "weaknesses": [],
    "improvement_areas": [],
    "recommended_topics": []
}}
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )

    return response.parsed
