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
        model="gemini-2.5-flash", contents=prompt)
    return response.text
       







def generate_followup_question(previous_question,user_answer,role, experience_level, difficulty):
    prompt = f"""
You are a senior technical interviewer at a top product-based company.

Role: {role}
Experience Level: {experience_level}
Difficulty: {difficulty}

Previous Interview Question:
{previous_question}

Candidate's Answer:
{user_answer}

Your task:
- Analyze the candidate's answer.
- If the answer is correct, ask a deeper follow-up question on the same topic.
- If the answer is partially correct, ask a question that helps the candidate explain or improve their understanding.
- If the answer is incorrect, ask an easier follow-up question that tests the same concept.
- Keep the conversation natural like a real technical interview.
- Do NOT change the topic unless absolutely necessary.
- Return ONLY the follow-up interview question.
"""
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