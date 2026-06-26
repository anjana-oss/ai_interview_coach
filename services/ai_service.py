from google import genai
from dotenv import load_dotenv
import os
import json
load_dotenv()


api_key = os.getenv("GEMINI_KEY")
client = genai.Client(api_key=api_key)


def generate_question(role, experience_level, difficulty):
    prompt = f"""generate one{difficulty}interview question for a {experience_level}{role}.return only the question"""
    response = client.models.generate_content(
        model="gemini-2.5-flash", contents=prompt
    )
    return response.text


def evaluate_answer(question,answer):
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
    Return only valid json.
    Evaluate the candidate based on:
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
    "feedback":""
       }}

    Do not write markdown.
    Do not use ```json.
    Return only the JSON object."""

    response=client.models.generate_content(model="gemini-2.5-flash",contents=prompt)
    
    result=json.loads(response.text) #make dictionart to string-
    return result