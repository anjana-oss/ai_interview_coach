from groq import Groq
import os
from dotenv import load_dotenv

load_dotenv()

client=Groq(api_key=os.getenv("qroq_key"))

def generate_question(role, experience_level, difficulty):
    prompt = f"""generate one{difficulty}interview question for a {experience_level}{role}.return only the question"""
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile", messages=[{"role":"user","content":prompt}]
    )
    return response.choices[0].message.content
       
       
       
       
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
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile", messages=[{"role":"user","content":prompt}]
    )
    return response.choices[0].message.content



