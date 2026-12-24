from google import genai
from dotenv import load_dotenv
import os
import json
from schemas_evaluaton import EvaluationResponse
from google.genai import types
from providers.context_builder import build_context
from groq import Groq

load_dotenv()

api_key = os.getenv("GEMINI_KEY")

from google import genai
from google.genai import types

api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GEMINI_KEY")
client = (
    genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=10 * 1000,
            retry_options=types.HttpRetryOptions(
                attempts=2,
                initial_delay=0.5,
                http_status_codes=[408, 429, 500, 502, 503, 504],
            ),
        ),
    )
    if api_key
    else None
)

groq_api_key = os.getenv("GROQ_API_KEY")
groq_client = Groq(api_key=groq_api_key) if groq_api_key else None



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

def generate_with_failover(prompt: str, json_mode: bool = False) -> str:
    try:
        config = types.GenerateContentConfig(
            response_mime_type="application/json" if json_mode else "text/plain"
        )
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=config,
        )
        return response.text
    except Exception as e:
        print(f"[LLM Failover] Gemini failed ({e}); switching to Groq.")
        kwargs = {
            "model": "llama-3.3-70b-versatile",
            "messages": [{"role": "user", "content": prompt}],
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        fallback = groq_client.chat.completions.create(**kwargs)
        return fallback.choices[0].message.content
    
    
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
    return generate_with_failover(prompt)

    
def generate_followup_question(context: str):
    if client is None:
        raise RuntimeError("GEMINI_KEY is not configured")

    return generate_with_failover(context)


def evaluate_answer(question, answer):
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

    raw_json = generate_with_failover(prompt, json_mode=True)
    if not raw_json:
        raise ValueError("LLM didn't return any valid evaluation")
    return EvaluationResponse.model_validate_json(raw_json)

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
